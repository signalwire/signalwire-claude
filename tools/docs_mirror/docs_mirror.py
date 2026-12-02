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
        or as gone when it was never recorded; pages that failed to load are under errors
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
FENCE = re.compile(r"^```.*?^```[^\n]*\n?", re.M | re.S)
# Anchored so a bold code span mentioned mid-sentence is not taken for a property.
SWML_PROP = re.compile(r"^\s*(?:[-*]\s+)?\*\*`([^`]+)`\*\*\s+`[^`]+`(.*)$", re.M)
REST_FIELD = re.compile(r"^\s*[-*]\s+`([A-Za-z_][\w\-]*)`\s+\(", re.M)
VALUE_TRIGGER = re.compile(
    r"\b(allowed|possible|supported|valid)\b[^`]*?\b(values?|names?|codecs?)\b", re.I
)
BULLET_VALUE = re.compile(r"^\s*[-*]\s+`([^`]+)`")
DESCRIBED_VALUE = re.compile(r"^\s*[-*]\s+`([^`]+)`\s+[—–:-]\s", re.M)
TABLE_VALUE = re.compile(r"^\|\s*`([^`]+)`\s*\|", re.M)
BOLD_VARIABLE = re.compile(r"\*\*([a-z][a-z0-9_]*):\*\*", re.M)
CODE_SPAN = re.compile(r"`([^`]+)`")
ENDPOINT = re.compile(r"^(GET|POST|PUT|PATCH|DELETE)\s+(\S+)", re.M)
STATUS = re.compile(r"^#{2,4}\s+([1-5]\d\d)\b", re.M)
DEFAULT = re.compile(r"\bdefault:\s*(.+)$")
DEFAULT_LINE = re.compile(r"^\*\*Default:\*\*\s*(.+)$")
FRESHNESS = re.compile(r"(verified against live docs: )(\d{4}-\d{2}-\d{2}|never)")
SINGLE_TOKEN = re.compile(r"^[\w.+\-@:/]+$")
RETRY_DELAY = 2  # seconds before the one retry of a page that failed to load
# HTTPError and URLError are OSErrors too, as is a timeout.
TRANSIENT_ERRORS = (OSError, http.client.HTTPException, UnicodeDecodeError)


def strip_boilerplate(md: str) -> str:
    return BOILERPLATE.sub("", md).lstrip("\n")


def _prose(md: str) -> str:
    return FENCE.sub("", strip_boilerplate(md))


def _leaf(name: str) -> str:
    return name.split(".")[-1].replace("[]", "")


def _is_value(token: str) -> bool:
    return bool(token) and " " not in token


def extract_identifiers(md: str) -> dict[str, set[str]]:
    text = _prose(md)
    fields = {_leaf(m.group(1)) for m in SWML_PROP.finditer(text)}
    fields |= set(REST_FIELD.findall(text))
    fields |= set(BOLD_VARIABLE.findall(text))

    values: set[str] = set()
    lines = text.splitlines()
    for i, line in enumerate(lines):
        trigger = VALUE_TRIGGER.search(line)
        if not trigger:
            continue
        values |= {v for v in CODE_SPAN.findall(line[trigger.end():]) if _is_value(v)}
        if line.rstrip().endswith(":"):
            for following in lines[i + 1:]:
                if not following.strip():
                    continue
                bullet = BULLET_VALUE.match(following)
                if not bullet:
                    break
                if _is_value(bullet.group(1)):
                    values.add(bullet.group(1))

    values |= {v for v in DESCRIBED_VALUE.findall(text) + TABLE_VALUE.findall(text) if _is_value(v)}

    endpoints = {
        f"{verb} {unquote(urlparse(url).path)}"
        for verb, url in ENDPOINT.findall(text)
        if url.startswith("http")
    }
    status = set(STATUS.findall(text))
    return {"fields": fields, "values": values, "endpoints": endpoints, "status": status}


def _concrete_default(text: str) -> str | None:
    """The literal default value, or None when the default is descriptive."""
    text = text.replace("\\", "").strip().rstrip(".")
    text = re.sub(r"^`([^`]+)`$", r"\1", text)  # a whole value in one code span: `swml app`
    words = text.split()
    if not words:
        return None
    first = words[0].strip("[]'\"`()")
    if not SINGLE_TOKEN.match(first):
        return None
    if len(words) == 1 or re.fullmatch(r"-?\d+(\.\d+)?", first):
        return first
    if len(words) <= 3 and first[0].islower() and all(SINGLE_TOKEN.match(w) for w in words):
        return " ".join(words)
    return None


def _path(name: str) -> str:
    return name.replace("[]", "")


def extract_defaults(md: str) -> list[tuple[str, str]]:
    """(property path, concrete default) pairs. Descriptive defaults are skipped."""
    out = []
    current = None
    for line in _prose(md).splitlines():
        if line.startswith("#") or REST_FIELD.match(line):
            current = None  # a heading or a REST field ends the previous property's scope
        prop = SWML_PROP.match(line)
        if prop:
            current = _path(prop.group(1))
            d = DEFAULT.search(prop.group(2))
        else:
            d = DEFAULT_LINE.match(line.strip()) if current else None
        value = _concrete_default(d.group(1)) if d else None
        if value:
            out.append((current, value))
    return out


def _word(token: str) -> re.Pattern:
    return re.compile(rf"(?<![\w\-]){re.escape(token)}(?![\w\-])")


def _endpoint(token: str) -> re.Pattern:
    """Like _word, but `GET /a` must not match inside `GET /a/{id}`."""
    return re.compile(rf"(?<![\w\-]){re.escape(token)}(?![\w\-/{{])")


def _code(text: str) -> list[str]:
    """Fenced block bodies plus inline code spans, matched one line at a time."""
    code, in_fence = [], False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
        elif in_fence:
            code.append(line)
        else:
            code += CODE_SPAN.findall(line)
    return code


def _in_code(name: str, text: str) -> bool:
    pattern = _word(name)
    return any(pattern.search(span) for span in _code(text))


def _default_holders(path: str, lines: list[tuple[str, list[str]]]) -> list[str]:
    """Lines (given with their code spans) that name the property by its full path,
    or by its leaf name standing alone.

    A leaf inside some other dotted path (`b.id` when looking for `a.id`) doesn't count,
    so a default written on a sibling's line is caught.
    """
    full, bare = _word(path), re.compile(rf"(?<![\w\-.]){re.escape(_leaf(path))}(?![\w\-.\[])")
    return [l for l, spans in lines if any(full.search(s) or bare.search(s) for s in spans)]


@dataclass
class Coverage:
    missing: dict[str, set[str]] = field(default_factory=dict)
    bad_defaults: list[tuple[str, str]] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not any(self.missing.values()) and not self.bad_defaults

    def render(self) -> str:
        if self.ok:
            return "coverage OK"
        parts = [f"missing {k}: {', '.join(sorted(v))}" for k, v in self.missing.items() if v]
        parts += [f"default for `{n}` should be {v}" for n, v in self.bad_defaults]
        return "\n".join(parts)


def coverage(sources: list[str], condensed: str) -> Coverage:
    wanted: dict[str, set[str]] = {"fields": set(), "values": set(), "endpoints": set(), "status": set()}
    defaults: set[tuple[str, str]] = set()
    for src in sources:
        for k, v in extract_identifiers(src).items():
            wanted[k] |= v
        defaults |= set(extract_defaults(src))

    report = Coverage()
    for kind, tokens in wanted.items():
        if kind == "fields":
            report.missing[kind] = {t for t in tokens if not _in_code(t, condensed)}
        elif kind == "endpoints":
            report.missing[kind] = {t for t in tokens if not _endpoint(t).search(condensed)}
        else:
            report.missing[kind] = {t for t in tokens if not _word(t).search(condensed)}

    lines = [(l, _code(_path(l))) for l in condensed.splitlines()]
    for name, value in sorted(defaults):
        holders = _default_holders(name, lines)
        if holders and not any(_word(value).search(l) for l in holders):
            report.bad_defaults.append((name, value))
    return report


def content_hash(md: str) -> str:
    return hashlib.sha256(strip_boilerplate(md).strip().encode()).hexdigest()


def changed_pages(
    manifest: dict, fresh: dict[str, str], gone: set[str] = frozenset(), errors: dict[str, str] | None = None
) -> dict:
    """A page that failed to load is listed under errors and nowhere else, never as removed."""
    errors = errors or {}
    return {
        "changed": sorted(u for u, h in fresh.items() if u in manifest and manifest[u]["sha256"] != h),
        "new": sorted(u for u in fresh if u not in manifest),
        "removed": sorted(u for u in manifest if u not in fresh and u not in errors),
        "gone": sorted(u for u in gone if u not in manifest),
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


def _get(url: str) -> str:
    req = urllib.request.Request(url, headers={"Accept": "text/markdown", "User-Agent": "signalwire-skill-docs-mirror/1.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        md = r.read().decode()
    # The docs site answers a missing page with 200 and a "Page Not Found" body.
    if strip_boilerplate(md).startswith("# Page Not Found\n"):
        raise urllib.error.HTTPError(url, 404, "Page Not Found", {}, None)
    return md


def read_url_list(text: str) -> list[str]:
    """URLs from a pages.txt-style list: one per line, '#' comments and blank lines ignored."""
    return [s for line in text.splitlines() if (s := line.strip()) and not s.startswith("#")]


def _fetch_hash(url: str) -> tuple[str | None, str | None]:
    """(hash, None) for a page that loaded, (None, None) for one that is gone (404/410),
    (None, error) for one that failed."""
    try:
        return content_hash(fetch(url)), None
    except TRANSIENT_ERRORS as e:
        return None, None if _gone(e) else (str(e) or type(e).__name__)


def fetch_hashes(urls: list[str]) -> tuple[dict[str, str], set[str], dict[str, str]]:
    """(hash of each page that loaded, pages that are gone, pages that failed to load with the error)."""
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = dict(zip(urls, pool.map(_fetch_hash, urls)))
    hashes = {u: h for u, (h, _) in results.items() if h}
    errors = {u: e for u, (_, e) in results.items() if e}
    gone = {u for u, (h, e) in results.items() if not h and not e}
    return hashes, gone, errors


def local_path(url: str) -> str:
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

    if a.cmd == "fetch":
        out = Path(a.out)
        for url in a.urls:
            md = fetch(url)
            dest = out / local_path(url)
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_text(md)
            print(f"{approx_tokens(md):>7}  {dest}")
    elif a.cmd == "record":
        cache, manifest_path = Path(a.cache), Path(a.manifest)
        missing = [u for u in a.urls if not (cache / local_path(u)).exists()]
        if missing:
            sys.exit("not fetched, so nothing to record: " + ", ".join(missing))
        manifest = read_manifest(manifest_path)
        for url in a.urls:
            md = (cache / local_path(url)).read_text()
            manifest[url] = {"path": local_path(url), "sha256": content_hash(md), "recorded": date.today().isoformat()}
        manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    elif a.cmd == "check":
        fresh, gone, errors = fetch_hashes(a.urls)
        print(json.dumps(changed_pages(read_manifest(Path(a.manifest)), fresh, gone, errors), indent=2))
    elif a.cmd == "coverage":
        report = coverage([Path(s).read_text() for s in a.sources], Path(a.condensed).read_text())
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
