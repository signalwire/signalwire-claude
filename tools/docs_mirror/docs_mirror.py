#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Mechanical half of the docs mirror: fetch, hash, coverage check, freshness stamp.

Condensing is done by an agent following CONDENSING.md. This script does the
parts that must never vary, and the coverage check that catches a condensed
file dropping a parameter, enum value, endpoint, status code, or default.

  docs_mirror.py fetch --out DIR [--urls-file FILE]... [URL...]
        save pages under DIR; the manifest is not touched
  docs_mirror.py record --cache DIR --manifest FILE [--urls-file FILE]... [URL...]
        mark pages processed: store the hash of each page's copy under DIR
  docs_mirror.py check --manifest FILE [--urls-file FILE]... [URL...]
        list changed/new/removed pages; a page returning 404 or 410 counts as removed,
        or as gone when it was never recorded; a redirected page is under moved, and
        pages that failed to load are under errors
  docs_mirror.py coverage --condensed FILE SRC... exit 1 if anything is missing
  docs_mirror.py stamp SKILL.md YYYY-MM-DD       update the freshness date
  docs_mirror.py tokens FILE...                  approximate token counts
"""
import argparse
import hashlib
import http.client
import json
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from urllib.parse import unquote, urlparse

BOILERPLATE = re.compile(r"^> (This page is for|Fetch clean Markdown)\b.*\n?", re.M)
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
# Anchored so a bold code span mentioned mid-sentence is not taken for a property.
SWML_PROP = re.compile(r"^\s*(?:[-*]\s+)?\*\*`([^`]+)`\*\*\s+`[^`]+`(.*)$", re.M)
REST_FIELD = re.compile(r"^\s*[-*]\s+`([A-Za-z_][^`\s]*)`\s+\(([^)\n]*)\)?", re.M)
VALUE_TRIGGER = re.compile(
    r"\b(allowed|possible|supported|valid)\b[^`]*?\b(values?|names?|codecs?)\b", re.I
)
BULLET_VALUE = re.compile(r"^\s*[-*]\s+`([^`]+)`")
DESCRIBED_VALUE = re.compile(r"^\s*[-*]\s+`([^`]+)`[ \t]+[—–:-][ \t]", re.M)
TABLE_ROW = re.compile(r"^\|.*\|\s*$")
TABLE_SEPARATOR = re.compile(r"^\|[\s:|-]+\|\s*$")
CODE_CELL = re.compile(r"^`([^`]+)`$")
BOLD_VARIABLE = re.compile(r"\*\*([a-z][a-z0-9_]*):\*\*", re.M)
CODE_SPAN = re.compile(r"`([^`]+)`")
ENDPOINT = re.compile(r"^(GET|POST|PUT|PATCH|DELETE)\s+(\S+)", re.M)
STATUS = re.compile(r"^#{2,4}\s+([1-5]\d\d)\b", re.M)
DEFAULT = re.compile(r"\bdefault:\**\s*(.+)$", re.I)
DEFAULT_LINE = re.compile(r"^\*\*Default:\*\*\s*(.+)$")
# A condensed line that states a default. Looser than the two above: condensed files
# write "default 60" or "(default: 60)" in free form.
STATES_DEFAULT = re.compile(r"\bdefaults?\b", re.I)
# The code span a condensed line starts with: the name of the property the line describes.
OWN_NAME = re.compile(r"^\s*(?:[-*]\s+)?`([^`]+)`")
FRESHNESS = re.compile(r"(verified against live docs: )(\d{4}-\d{2}-\d{2}|never)")
# Where a plain default ends: a comma or period followed by a space, a semicolon, an opening
# parenthesis, or a spaced dash. A comma inside a token (spell,number or 1,000) doesn't end it.
VALUE_END = re.compile(r"[,.]\s|;|\s\(|\s[—–-]\s")
SINGLE_TOKEN = re.compile(r"^[\w.+\-@:/]+(,[\w.+\-@:/]+)*$")  # spell,number
NUMBER = re.compile(r"-?(\d{1,3}(,\d{3})+|\d+)(\.\d+)?")
# Ends a token so a number doesn't match inside a longer one (`0` in `0.5` or `10.0`).
WORD_END = r"(?![\w\-])(?!\.\d)"
# The page lists. A recorded page in neither is reported as removed.
LIST_FILES = [Path(__file__).parent / "pages.txt", Path(__file__).parent / "watch.txt"]
RETRY_DELAY = 2  # seconds before the one retry of a page that failed to load
# HTTPError and URLError are OSErrors too, as is a timeout.
TRANSIENT_ERRORS = (OSError, http.client.HTTPException, UnicodeDecodeError)


def strip_boilerplate(md: str) -> str:
    return BOILERPLATE.sub("", md).lstrip("\n")


def _lines(text: str):
    """(kind, line) for each line: "fence" for a fence delimiter, "code" inside a fenced
    block, "prose" otherwise. A fence closes only on a fence at least as long as the one
    that opened it, of the same character (``` or ~~~), so a ```` block can wrap ``` blocks.
    A line with more backticks after the opening run (```js```) is inline code, not a fence,
    and a fence that never closes leaves the rest of the text as prose."""
    opener, block = "", []
    for line in text.splitlines():
        fence = FENCE.match(line)
        run = fence.group(1) if fence else ""
        if not opener and fence and "`" not in line[fence.end():]:
            opener, block = run, [line]
        elif opener and run[:1] == opener[0] and len(run) >= len(opener) and not line.strip().strip(run[0]):
            yield "fence", block[0]
            yield from (("code", l) for l in block[1:])
            yield "fence", line
            opener, block = "", []
        elif opener:
            block.append(line)
        else:
            yield "prose", line
    yield from (("prose", l) for l in block)


def _prose(md: str) -> str:
    return "\n".join(line for kind, line in _lines(strip_boilerplate(md)) if kind == "prose")


def _leaf(name: str) -> str:
    return name.split(".")[-1].replace("[]", "")


def _value(token: str) -> str | None:
    """The enum value a code span names, or None when it isn't one.

    Quotes around a value are dropped. Property paths (`a[].b`), prefixes (`X-`) and
    placeholders (`<YOUR_SPACE>`) are not values. Grouped numbers (`1,000`) are: they bound allowed ranges.
    """
    token = re.sub(r"^([\"'])(.+)\1$", r"\2", token)
    if not token or " " in token or "[]" in token or token.endswith("-") or re.fullmatch(r"<[^>]+>", token):
        return None
    return token


def _values(tokens) -> set[str]:
    return {v for t in tokens if (v := _value(t))}


def _table_cells(text: str) -> list[str]:
    """Table cells that are a single code span, except in a column headed Type."""
    cells, skip, in_table = [], set(), False
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if not TABLE_ROW.match(line):
            in_table = False
            continue
        if TABLE_SEPARATOR.match(line):
            continue
        row = [c.strip() for c in line.strip().strip("|").split("|")]
        if not in_table:
            in_table = True
            if i + 1 < len(lines) and TABLE_SEPARATOR.match(lines[i + 1]):  # a header row
                skip = {j for j, c in enumerate(row) if c.strip("`*").lower() == "type"}
                continue
            skip = set()
        cells += [m.group(1) for j, c in enumerate(row) if j not in skip and (m := CODE_CELL.match(c))]
    return cells


def extract_identifiers(md: str) -> dict[str, set[str]]:
    text = _prose(md)
    fields = {_leaf(m.group(1)) for m in SWML_PROP.finditer(text)}
    fields |= {_leaf(m.group(1)) for m in REST_FIELD.finditer(text)}
    fields |= set(BOLD_VARIABLE.findall(text))

    values: set[str] = set()
    lines = text.splitlines()
    for i, line in enumerate(lines):
        trigger = VALUE_TRIGGER.search(line)
        if not trigger:
            continue
        values |= _values(CODE_SPAN.findall(line[trigger.end():]))
        if line.rstrip().endswith(":"):
            for following in lines[i + 1:]:
                if not following.strip():
                    continue
                bullet = BULLET_VALUE.match(following)
                if not bullet:
                    break
                values |= _values([bullet.group(1)])

    values |= _values(DESCRIBED_VALUE.findall(text) + _table_cells(text))

    endpoints = {
        f"{verb} {unquote(urlparse(url).path)}"
        for verb, url in ENDPOINT.findall(text)
        if url.startswith("http")
    }
    status = set(STATUS.findall(text))
    return {"fields": fields, "values": values, "endpoints": endpoints, "status": status}


def _concrete_default(text: str) -> str | None:
    """The literal default value, or None when the default is descriptive."""
    text = text.replace("\\", "").strip()
    if span := CODE_SPAN.match(text):  # `swml app`, or `bar`. Only used when x.
        text = span.group(1)
    else:  # the value ends where a clause starts: "none, unless set", "false (when unset)"
        text = VALUE_END.split(text, maxsplit=1)[0]
    words = text.rstrip(".").split()
    if not words:
        return None
    first = words[0].strip("[]'\"`()")
    if NUMBER.fullmatch(first):
        return first
    if not SINGLE_TOKEN.match(first):
        return None
    if len(words) == 1:
        return first
    if len(words) <= 3 and first[0].islower() and all(SINGLE_TOKEN.match(w) for w in words):
        return " ".join(words)
    return None


def _path(name: str) -> str:
    return name.replace("[]", "")


NEXT_ATTRIBUTE = re.compile(r",\s*(?=[\w ]+:)")


def extract_defaults(md: str) -> list[tuple[str, str]]:
    """(property path, concrete default) pairs. Descriptive defaults are skipped."""
    out = []
    current = None
    for line in _prose(md).splitlines():
        if line.startswith("#"):
            current = None  # a heading ends the previous property's scope
        if prop := SWML_PROP.match(line) or REST_FIELD.match(line):
            current = _path(prop.group(1))
            d = DEFAULT.search(prop.group(2))
        else:
            d = DEFAULT_LINE.match(line.strip()) if current else None
        # A REST field's parentheses can go on after the default: "default: 50, max: 100".
        value = _concrete_default(NEXT_ATTRIBUTE.split(d.group(1), maxsplit=1)[0]) if d else None
        if value:
            out.append((current, value))
    return out


def _word(token: str) -> re.Pattern:
    """`token` as a whole word; a number doesn't match inside a longer one (`0` in `0.5` or `10.0`)."""
    return re.compile(rf"(?<![\w\-])(?<!\d\.){re.escape(token)}{WORD_END}")


def _stated_default(value: str) -> re.Pattern:
    """`value` given as the default: "default 60", "(default: `60`)", "defaults to 60", "default [60]"."""
    return re.compile(rf"\bdefaults?(?:\s+(?:to|is))?[\s:=*]*[\[(`'\"]*{re.escape(value)}{WORD_END}", re.I)


def _endpoint(token: str) -> re.Pattern:
    """`GET /a`, also written with a host (`GET https://{Your_Space_Name}.signalwire.com/a`),
    but not matching inside `GET /a/{id}`."""
    verb, path = token.split(" ", 1)
    return re.compile(rf"(?<![\w\-]){verb}\s+(?:https?://[^\s/]+)?{re.escape(path)}(?![\w\-/{{])")


@dataclass
class CondensedLine:
    text: str
    spans: list[str]  # inline code spans, `[]` removed; empty for lines in a fenced block
    path: str | None  # the property the line describes, with its indented parents: connect.timeout


def _condensed_lines(text: str) -> list[CondensedLine]:
    out, parents = [], []  # parents: (indent, name) of the enclosing bullets
    for kind, line in _lines(text):
        if kind != "prose":
            out.append(CondensedLine(line, [], None))
            continue
        if line.startswith("#"):
            parents = []
        path = None
        if m := OWN_NAME.match(line):
            indent = len(line) - len(line.lstrip())
            parents = [p for p in parents if p[0] < indent] + [(indent, _path(m.group(1)))]
            path = ".".join(name for _, name in parents)
        out.append(CondensedLine(line, CODE_SPAN.findall(_path(line)), path))
    return out


def _is_suffix(short: str, path: str) -> bool:
    """`short` names `path` by its last segments: `timeout` and `parallel.timeout` name
    `connect.parallel.timeout`; `b.id` doesn't name `a.id`."""
    return path == short or path.endswith("." + short)


def _default_holders(path: str, lines: list[CondensedLine]) -> list[str]:
    """Lines that describe the property or mention it by a trailing part of its path.
    Narrowed, in order of preference, to the lines that describe it and state a default,
    then any that describe it, then any that state a default, so a cross-reference can't
    vouch for the value. A line describes the property when it starts with its name and
    its indented parents complete a trailing part of the path."""
    segments = path.split(".")
    mentions = [re.compile(rf"(?<![\w\-.]){re.escape('.'.join(segments[i:]))}(?![\w\-.\[])")
                for i in range(len(segments))]
    # A source property with no parent path (its scope came from a heading) is described by
    # any line whose path ends in its name.
    describes = (lambda p: _is_suffix(path, p)) if "." not in path else (lambda p: _is_suffix(p, path))
    own = [l.text for l in lines if l.path and describes(l.path)]
    holders = own + [l.text for l in lines if l.text not in own
                     and any(m.search(s) for m in mentions for s in l.spans)]
    stating = [l for l in holders if STATES_DEFAULT.search(l)]
    return [l for l in own if l in stating] or own or stating or holders


@dataclass
class Coverage:
    missing: dict[str, set[str]] = field(default_factory=dict)
    bad_defaults: list[tuple[str, str]] = field(default_factory=list)
    unchecked: list[str] = field(default_factory=list)  # sources with nothing the check recognizes

    @property
    def ok(self) -> bool:
        return not any(self.missing.values()) and not self.bad_defaults

    def render(self) -> str:
        parts = [f"missing {k}: {', '.join(sorted(v))}" for k, v in self.missing.items() if v]
        parts += [f"default for `{n}` should be {v}" for n, v in self.bad_defaults]
        parts = parts or ["coverage OK"]
        parts += [f"unchecked: {n} has no fields, values, endpoints, status codes or defaults the check "
                  "recognizes; verify it by hand" for n in self.unchecked]
        return "\n".join(parts)


def coverage(sources: list[str], condensed: str, names: list[str] | None = None) -> Coverage:
    names = names or [f"source {i + 1}" for i in range(len(sources))]
    wanted: dict[str, set[str]] = {"fields": set(), "values": set(), "endpoints": set(), "status": set()}
    defaults: set[tuple[str, str]] = set()
    report = Coverage()
    for name, src in zip(names, sources, strict=True):
        ids, src_defaults = extract_identifiers(src), extract_defaults(src)
        if not any(ids.values()) and not src_defaults:
            report.unchecked.append(name)
        for k, v in ids.items():
            wanted[k] |= v
        defaults |= set(src_defaults)

    lines = _condensed_lines(condensed)
    spans = [s for l in lines for s in l.spans]
    for kind, tokens in wanted.items():
        if kind in ("fields", "values"):
            report.missing[kind] = {t for t in tokens if not any(map(_word(t).search, spans))}
        elif kind == "endpoints":
            report.missing[kind] = {t for t in tokens if not _endpoint(t).search(condensed)}
        else:
            report.missing[kind] = {t for t in tokens if not _word(t).search(condensed)}

    for name, value in sorted(defaults):
        holders = _default_holders(name, lines)
        if not any(map(_stated_default(value).search, holders)):  # no holder: only in an example, or nowhere
            report.bad_defaults.append((name, value))
    return report


def content_hash(md: str) -> str:
    return hashlib.sha256(strip_boilerplate(md).strip().encode()).hexdigest()


def changed_pages(
    manifest: dict, fresh: dict[str, str], gone: set[str] = frozenset(),
    moved: dict[str, str] | None = None, errors: dict[str, str] | None = None,
    listed: set[str] | None = None,
) -> dict:
    """A page that moved or failed to load is listed under moved or errors and nowhere else.

    A recorded page is removed when it is gone, or when it is in none of the lists
    (`listed`). One that is still listed but wasn't checked this run is left alone.
    Without `listed`, every recorded page that wasn't fetched counts as removed."""
    moved, errors = moved or {}, errors or {}
    return {
        "changed": sorted(u for u, h in fresh.items() if u in manifest and manifest[u]["sha256"] != h),
        "new": sorted(u for u in fresh if u not in manifest),
        "removed": sorted(u for u in manifest if u not in fresh and u not in moved and u not in errors
                          and (listed is None or u in gone or u not in listed)),
        "gone": sorted(u for u in gone if u not in manifest),
        "moved": dict(sorted(moved.items())),
        "errors": dict(sorted(errors.items())),
    }


def stamp_freshness(skill_md: str, day: str) -> str:
    # A malformed date would stop FRESHNESS matching, so every later stamp would fail.
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
        raise ValueError(f"not a YYYY-MM-DD date: {day!r}")
    date.fromisoformat(day)
    if not FRESHNESS.search(skill_md):
        raise ValueError("SKILL.md has no 'verified against live docs: YYYY-MM-DD' (or 'never') line")
    return FRESHNESS.sub(rf"\g<1>{day}", skill_md)


def approx_tokens(text: str) -> int:
    return round(len(text) / 4)


class BadURL(ValueError):
    """Not an http(s) URL, so there is nothing to fetch."""


class Moved(Exception):
    """The page redirected elsewhere; the list should name the new URL."""

    def __init__(self, url: str, target: str):
        super().__init__(f"{url} redirects to {target}")
        self.target = target


def _gone(e: Exception) -> bool:
    return isinstance(e, urllib.error.HTTPError) and e.code in (404, 410)


def fetch(url: str) -> str:
    """The page's markdown. Retries a transient failure once; a 404 or 410 raises at once."""
    try:
        return _get(url)
    except TRANSIENT_ERRORS as e:
        if _gone(e):
            raise
    time.sleep(RETRY_DELAY)
    return _get(url)


def _check_url(url: str) -> None:
    """Refuse a URL that isn't http(s), or that local_path can't map to one file under the cache."""
    parts = urlparse(url)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise BadURL(f"not an http(s) URL: {url}")
    if parts.query or ".." in parts.path.split("/"):
        raise BadURL(f"URL with a query or '..' segment: {url}")
    if not url.isascii():
        raise BadURL(f"URL with non-ASCII characters (percent-encode them): {url}")


def _get(url: str) -> str:
    _check_url(url)
    req = urllib.request.Request(url, headers={"Accept": "text/markdown", "User-Agent": "signalwire-skill-docs-mirror/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        if r.geturl() != url:
            raise Moved(url, r.geturl())
        md = r.read().decode().replace("\r\n", "\n")
    # The docs site answers a missing page with 200 and a "Page Not Found" body.
    if strip_boilerplate(md).split("\n", 1)[0].strip() == "# Page Not Found":
        raise urllib.error.HTTPError(url, 404, "Page Not Found", {}, None)
    return md


def read_url_list(text: str) -> list[str]:
    """URLs from a pages.txt-style list: one per line, '#' comments and blank lines ignored."""
    return [s for line in text.splitlines() if (s := line.strip()) and not s.startswith("#")]


@dataclass
class Loaded:
    """One page's fetch: its markdown, where it moved, or why it failed. All None means gone (404/410)."""
    md: str | None = None
    moved: str | None = None
    error: str | None = None

    @property
    def gone(self) -> bool:
        return self.md is None and self.moved is None and self.error is None

    def problem(self) -> str | None:
        """Why the page has no markdown, or None when it loaded."""
        if self.md is not None:
            return None
        return self.error or (f"moved to {self.moved}" if self.moved else "gone")


def _load(url: str) -> Loaded:
    try:
        return Loaded(md=fetch(url))
    except Moved as e:
        return Loaded(moved=e.target)
    except (*TRANSIENT_ERRORS, BadURL) as e:
        return Loaded() if _gone(e) else Loaded(error=str(e) or type(e).__name__)


def load_all(urls: list[str]) -> dict[str, Loaded]:
    with ThreadPoolExecutor(max_workers=8) as pool:
        return dict(zip(urls, pool.map(_load, urls)))


def fetch_hashes(urls: list[str]) -> dict:
    """Hashes of the pages that loaded, plus the pages that are gone, moved, or failed to load."""
    loaded = load_all(urls)
    return {
        "fresh": {u: content_hash(r.md) for u, r in loaded.items() if r.md is not None},
        "gone": {u for u, r in loaded.items() if r.gone},
        "moved": {u: r.moved for u, r in loaded.items() if r.moved},
        "errors": {u: r.error for u, r in loaded.items() if r.error},
    }


def local_path(url: str) -> str:
    _check_url(url)
    path = urlparse(url).path.removeprefix("/docs/").lstrip("/")
    return path if path.endswith(".md") else path + ".md"


def read_manifest(path: Path) -> dict:
    return json.loads(path.read_text()) if path.exists() else {}


def main(argv: list[str]) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch"); f.add_argument("--out", required=True)
    r = sub.add_parser("record"); r.add_argument("--cache", required=True); r.add_argument("--manifest", required=True)
    c = sub.add_parser("check"); c.add_argument("--manifest", required=True)
    for cmd in (f, r, c):
        cmd.add_argument("--urls-file", action="append", default=[], help="pages.txt-style list of URLs; repeat for several lists")
        cmd.add_argument("urls", nargs="*")
    v = sub.add_parser("coverage"); v.add_argument("--condensed", required=True); v.add_argument("sources", nargs="+")
    s = sub.add_parser("stamp"); s.add_argument("skill_md"); s.add_argument("day")
    t = sub.add_parser("tokens"); t.add_argument("files", nargs="+")
    a = p.parse_args(argv)
    if a.cmd in ("fetch", "record", "check"):
        for name in a.urls_file:
            a.urls += read_url_list(Path(name).read_text())
        if not a.urls:
            # check would otherwise report every manifest entry as removed
            p.error(f"{a.cmd}: no URLs given")

    if a.cmd == "fetch":
        out, failed = Path(a.out), False
        for url, page in load_all(a.urls).items():
            if problem := page.problem():
                failed = True
                print(f"not fetched: {url}: {problem}", file=sys.stderr)
                continue
            dest = out / local_path(url)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(page.md)
            print(f"{approx_tokens(page.md):>7}  {dest}")
        return 1 if failed else 0
    elif a.cmd == "record":
        cache, manifest_path = Path(a.cache), Path(a.manifest)
        try:
            missing = [u for u in a.urls if not (cache / local_path(u)).exists()]
        except BadURL as e:
            sys.exit(str(e))
        if missing:
            sys.exit("not fetched, so nothing to record: " + ", ".join(missing))
        manifest = read_manifest(manifest_path)
        for url in a.urls:
            md = (cache / local_path(url)).read_text()
            manifest[url] = {"path": local_path(url), "sha256": content_hash(md), "recorded": date.today().isoformat()}
        manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    elif a.cmd == "check":
        listed = set(a.urls).union(*(read_url_list(f.read_text()) for f in LIST_FILES if f.exists()))
        report = changed_pages(read_manifest(Path(a.manifest)), **fetch_hashes(a.urls), listed=listed)
        print(json.dumps(report, indent=2))
    elif a.cmd == "coverage":
        report = coverage([Path(s).read_text() for s in a.sources], Path(a.condensed).read_text(), a.sources)
        print(report.render())
        return 0 if report.ok else 1
    elif a.cmd == "stamp":
        path = Path(a.skill_md)
        path.write_text(stamp_freshness(path.read_text(), a.day))
    elif a.cmd == "tokens":
        for name in a.files:
            print(f"{approx_tokens(Path(name).read_text()):>7}  {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
