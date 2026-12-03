#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["markdown-it-py>=3"]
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
from functools import cached_property
from datetime import date
from pathlib import Path
from urllib.parse import unquote, urlparse

from markdown_it import MarkdownIt
from markdown_it.tree import SyntaxTreeNode

BOILERPLATE = re.compile(r"^> (This page is for|Fetch clean Markdown)\b.*\n?", re.M)
# Phrases inside one line of text. Markdown structure (lists, fences, tables, code, bold)
# comes from the parser, not from these.
VALUE_TRIGGER = re.compile(
    r"\b(allowed|possible|supported|valid)\b[^`]*?\b(values?|names?|codecs?)\b", re.I
)
CODE_SPAN = re.compile(r"`([^`]+)`")
ENDPOINT = re.compile(r"^(GET|POST|PUT|PATCH|DELETE)\s+(\S+)")
STATUS = re.compile(r"^([1-5]\d\d)\b")
DEFAULT = re.compile(r"\bdefault:\s*(.+)$", re.I)
# A condensed line that states a default, in free form: "default 60" or "(default: 60)".
STATES_DEFAULT = re.compile(r"\bdefaults?\b", re.I)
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
MARKDOWN = MarkdownIt("commonmark").enable("table")
HTML_TAG = re.compile(r"<!--.*?-->|</?[A-Za-z][^>]*>", re.S)
# What may follow the code on a line that names a list's parent: `connect` object, `parallel[]` list:
OWNER_REST = re.compile(r"\s*(?:(?:object|array|list|map|dict)\b)?\s*:?\s*", re.I)


def strip_boilerplate(md: str) -> str:
    return BOILERPLATE.sub("", md).lstrip("\n")


@dataclass(frozen=True)
class Token:
    kind: str  # "text" or "code"
    content: str
    bold: bool = False

    @property
    def rendered(self) -> str:
        return f"`{self.content}`" if self.kind == "code" else self.content

    @property
    def solid(self) -> bool:
        return self.kind == "code" or bool(self.content.strip())


@dataclass(frozen=True)
class Line:
    """One line of a page's prose: a heading, a paragraph split at its line breaks, or a table
    row. Fenced code and rules produce no lines; indented blocks are read as prose, and HTML
    tags are dropped and what they wrap is read."""
    tokens: tuple[Token, ...]
    kind: str = "text"  # "heading", "text", or "row"
    level: int = 0  # heading level
    item_start: bool = False  # the first line of a list item
    bullet: bool = False  # in a bullet (not numbered) list
    parents: tuple[str, ...] = ()  # names of the enclosing list items
    followed_by: tuple[str, ...] = ()  # names of the list items right after this line
    cells: tuple[tuple[Token, ...], ...] = ()  # a table row's cells
    header: tuple[str, ...] = ()  # a table row's column headers, lowercased

    @property
    def item_first(self) -> bool:
        """The first line of a bullet list item."""
        return self.item_start and self.bullet

    @cached_property
    def text(self) -> str:
        return "".join(t.rendered for t in self.tokens)

    @cached_property
    def codes(self) -> list[str]:
        return [t.content for t in self.tokens if t.kind == "code"]

    @cached_property
    def solid(self) -> list[Token]:
        """The tokens that aren't blank text."""
        return [t for t in self.tokens if t.solid]

    @cached_property
    def lead(self) -> Token | None:
        """The code the line starts with, which names what the line describes."""
        return self.solid[0] if self.solid and self.solid[0].kind == "code" else None

    def rest(self, n: int) -> tuple[Token, ...]:
        """The tokens after the line's first `n` solid ones."""
        seen = 0
        for i, t in enumerate(self.tokens):
            if seen == n:
                return self.tokens[i:]
            seen += t.solid
        return ()

    def after(self, n: int) -> str:
        """The text after the line's first `n` solid tokens."""
        return "".join(t.rendered for t in self.rest(n))

    def codes_after(self, offset: int) -> list[str]:
        """Code in the line from character `offset` of `text` on."""
        out, pos = [], 0
        for t in self.tokens:
            if t.kind == "code" and pos >= offset:
                out.append(t.content)
            pos += len(t.rendered)
        return out

    @cached_property
    def path(self) -> str | None:
        """The property the line describes, with its list parents: `connect.timeout`."""
        return ".".join(map(_path, (*self.parents, self.lead.content))) if self.lead else None

    @cached_property
    def spans(self) -> list[str]:
        return [p for c in self.codes if (p := _path(c))]  # `[]` alone names nothing


def _tokens(inline: SyntaxTreeNode, bold: bool = False) -> list[Token | None]:
    """An inline node's text and code, with None at each line break."""
    out: list[Token | None] = []
    for node in inline.children:
        if node.type in ("text", "html_inline"):
            out.append(Token("text", node.content, bold))
        elif node.type == "code_inline":
            out.append(Token("code", node.content, bold))
        elif node.type in ("softbreak", "hardbreak"):
            out.append(None)
        else:  # strong, em, link, image, ...
            out += _tokens(node, bold or node.type == "strong")
    return out


def _split(inline: SyntaxTreeNode) -> list[tuple[Token, ...]]:
    lines: list[list[Token]] = [[]]
    for t in _tokens(inline):
        if t is None:
            lines.append([])
        else:
            lines[-1].append(t)
    return [tuple(l) for l in lines if l]


def _item_name(item: SyntaxTreeNode) -> str | None:
    first = item.children[0] if item.children else None
    lines = _split(first.children[0]) if first is not None and first.type == "paragraph" else []
    lead = Line(lines[0]).lead if lines else None
    return lead.content if lead else None


def _fence_closed(fence: SyntaxTreeNode) -> bool:
    """CommonMark runs a fence nothing closes to the end of the page, so a truncated page or a
    typo would hide everything after it. Such a fence is read as prose instead. A closed fence
    spans its content plus the opening and closing lines; an unclosed one, no closing line."""
    content = fence.content
    lines = content.count("\n") + (bool(content) and not content.endswith("\n"))  # a last line with no newline
    return fence.map[1] - fence.map[0] == lines + 2


def _parse(md: str) -> SyntaxTreeNode:
    return SyntaxTreeNode(MARKDOWN.parse(md))


def _blocks(node: SyntaxTreeNode) -> list[SyntaxTreeNode]:
    """`node`'s child blocks, with what a wrapper holds spliced in where the wrapper was, so a
    line and the list after it are neighbours whatever wraps either one: HTML (<Note>, <div>)
    loses its tags; four-space indentation, as inside MDX components such as <Tabs>, is read
    as prose, since the docs fence their examples; and so is a fence that nothing closes."""
    out = []
    for child in node.children:
        if child.type == "html_block" or child.type == "code_block" \
                or (child.type == "fence" and child.map and not _fence_closed(child)):
            content = child.content
            if child.type == "html_block":
                content = HTML_TAG.sub("", content)
                if content == child.content:  # <!-- unclosed, <!DOCTYPE>, <?xml?>: drop the "<", keep the text
                    content = content.replace("<", "", 1)
            out += _blocks(_parse(content))
        elif child.type == "blockquote":
            out += _blocks(child)
        else:
            out.append(child)
    return out


def _owner(blocks: list[SyntaxTreeNode], i: int, own_line: SyntaxTreeNode | None) -> str | None:
    """The name a list's items sit under when the block before it is a one-line paragraph
    that only names something: `connect` object, or `parallel[]` list:. A sentence that
    starts with code isn't one."""
    if i == 0 or blocks[i - 1].type != "paragraph" or blocks[i - 1] is own_line:
        return None  # nothing before it, or the paragraph is the list item's own first line
    lines = _split(blocks[i - 1].children[0])
    line = Line(lines[0]) if len(lines) == 1 else None
    if line and line.lead and OWNER_REST.fullmatch(line.after(1)):
        return line.lead.content
    return None


def _list_names(names: tuple[str | None, ...]) -> tuple[str, ...]:
    """The names of list items, up to the first item that doesn't start with code."""
    return names[:names.index(None)] if None in names else names


def _next_list(blocks: list[SyntaxTreeNode], i: int) -> tuple[str, ...]:
    """The names of the items of the list right after block `i`, if one follows."""
    after = blocks[i + 1] if i + 1 < len(blocks) else None
    if after is not None and after.type in ("bullet_list", "ordered_list"):
        return _list_names(tuple(map(_item_name, after.children)))
    return ()


def _walk(node: SyntaxTreeNode, parents: tuple[str, ...], item: str | None = None, bullet: bool = False,
          later: tuple[str | None, ...] = ()):
    """Lines under a block node. `item` is the name of the list item `node` is, if it is one:
    its first line is described with `parents`, everything after with the item's name added.
    `bullet` is set for an item of a bullet (not numbered) list, and `later` holds the names
    of the items after it in its list."""
    inner = (*parents, item) if item else parents
    # A list item's own first line is its first child, as _item_name reads it, even when
    # splicing moves other blocks to the front.
    own_line = node.children[0] if node.type == "list_item" and node.children else None
    blocks = _blocks(node)
    for i, child in enumerate(blocks):
        if child.type == "heading" and child.markup in ("-", "="):
            # A line directly above a --- rule parses as a heading; in these docs it's a
            # property line, not a title.
            yield from (Line(tokens, parents=inner) for tokens in _split(child.children[0]))
        elif child.type == "heading":
            for tokens in _split(child.children[0]):
                yield Line(tokens, kind="heading", level=int(child.tag[1]))
        elif child.type == "paragraph":
            lines = _split(child.children[0])  # empty for an image or a link with no text
            # The list items a "Valid values:" line introduces: the list right after it, or
            # when it ends a list item, the rest of that list.
            introduces = lines and Line(lines[-1]).text.rstrip().endswith(":")
            followed = (_next_list(blocks, i) or (_list_names(later) if i == len(blocks) - 1 else ())) \
                if introduces else ()
            for j, tokens in enumerate(lines):
                first = child is own_line and j == 0
                yield Line(tokens, item_start=first, bullet=bullet, parents=parents if first else inner,
                           followed_by=followed if j == len(lines) - 1 else ())
        elif child.type in ("bullet_list", "ordered_list"):
            names = tuple(map(_item_name, child.children))
            owner = _owner(blocks, i, own_line)
            for k, list_item in enumerate(child.children):
                yield from _walk(list_item, (*inner, owner) if owner else inner, names[k],
                                 child.type == "bullet_list", names[k + 1:])
        elif child.type == "table":
            yield from _table(child)
        # a closed fence, hr: nothing to read


def _table(table: SyntaxTreeNode):
    """One line per body row, its cells joined with " | " so phrases and defaults in any cell
    are read with the rest of the row."""
    header: tuple[str, ...] = ()
    for section in table.children:
        for row in section.children:
            cells = tuple(tuple(t for t in _tokens(c.children[0]) if t) if c.children else () for c in row.children)
            if section.type == "thead":
                header = tuple(Line(c).text.strip("`* ").lower() for c in cells)
                continue
            joined = [t for j, cell in enumerate(cells) for t in ((Token("text", " | "),) if j else ()) + cell]
            yield Line(tuple(joined), kind="row", cells=cells, header=header)


def page_lines(md: str) -> list[Line]:
    return list(_walk(_parse(strip_boilerplate(md)), ()))


def _leaf(name: str) -> str:
    return name.split(".")[-1].replace("[]", "")


def _path(name: str) -> str:
    return name.replace("[]", "")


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


def _property(line: Line) -> tuple[str, str] | None:
    """(name, the text that describes it) for a line that documents a property:
    a SWML property (**`connect.timeout`** `integer` — default: 60) or a REST field
    (- `volume` (double, optional, default: 0) — ...), whose details are in the parentheses."""
    lead, solid = line.lead, line.solid
    if not lead or line.kind != "text":
        return None
    if lead.bold and len(solid) > 1 and solid[1].kind == "code" and not solid[1].bold:
        return lead.content, line.after(2)
    rest = line.rest(1)
    if not (line.item_first and not lead.bold and re.fullmatch(r"[A-Za-z_]\S*", lead.content)
            and rest and rest[0].kind == "text" and rest[0].content.lstrip().startswith("(")):
        return None
    details = []  # the tokens up to the closing parenthesis
    for i, t in enumerate(rest):
        content = t.rendered.lstrip()[1:] if i == 0 else t.rendered
        if t.kind == "text" and ")" in content:
            details.append(content.split(")", 1)[0])
            break
        details.append(content)
    return lead.content, "".join(details)


def _described_value(line: Line) -> str | None:
    """`x` in a list item `- `x` — what x means`."""
    lead, rest = line.lead, line.rest(1)
    if line.item_first and lead and not lead.bold and rest and rest[0].kind == "text" \
            and re.match(r"[ \t]+[—–:-][ \t]", rest[0].content):
        return lead.content
    return None


def extract_identifiers(md: str | list[Line]) -> dict[str, set[str]]:
    """Fields, allowed values, endpoints and status codes on a page (markdown, or its lines)."""
    fields: set[str] = set()
    values: set[str] = set()
    endpoints: set[str] = set()
    status: set[str] = set()
    for line in page_lines(md) if isinstance(md, str) else md:
        if line.kind == "heading":
            if line.level in (2, 3, 4) and (code := STATUS.match(line.text)):
                status.add(code.group(1))
            continue
        if line.kind == "row":  # a cell that is one code span, outside the Type column
            for j, cell in enumerate(map(Line, line.cells)):
                column = line.header[j] if j < len(line.header) else ""
                if column != "type" and cell.lead and not cell.lead.bold and len(cell.solid) == 1:
                    values |= _values([cell.lead.content])
        if prop := _property(line):
            fields.add(_leaf(prop[0]))
        fields |= {t.content.strip()[:-1] for t in line.tokens
                   if t.bold and t.kind == "text" and re.fullmatch(r"\s*[a-z][a-z0-9_]*:\s*", t.content)}
        if trigger := VALUE_TRIGGER.search(line.text):
            values |= _values(line.codes_after(trigger.end()))
            if line.text.rstrip().endswith(":"):
                values |= _values(line.followed_by)
        if described := _described_value(line):
            values |= _values([described])
        if (endpoint := ENDPOINT.match(line.text)) and endpoint.group(2).startswith("http"):
            endpoints.add(f"{endpoint.group(1)} {unquote(urlparse(endpoint.group(2)).path)}")
    return {"fields": fields, "values": values, "endpoints": endpoints, "status": status}


def _json_object(text: str) -> str | None:
    """The JSON object `text` starts with, such as {"a": 1}, or None."""
    if not text.startswith("{"):
        return None
    try:
        value, end = json.JSONDecoder().raw_decode(text)
    except ValueError:
        return None
    return text[:end] if isinstance(value, dict) else None


def _concrete_default(text: str) -> str | None:
    """The literal default value, or None when the default is descriptive."""
    text = text.replace("\\", "").strip()
    # A default written as code ends with the code ("`bar`. Only used when x."). Code that is
    # one token, a list or a JSON object is the value exactly, whatever its shape: `%Y-%m-%d`,
    # `*.wav`, `{{var}}`. Code of several words reads like any other text, so `60 seconds`
    # gives 60 and `Not set` is descriptive. Balanced quotes around it are dropped.
    if span := CODE_SPAN.match(text):
        text = re.sub(r"^([\"'])([^\"']*)\1$", r"\2", span.group(1).strip())
        if text and len(text.split()) == 1:
            return _list_default(text) if _bracketed(text) else _json_object(text) or text
    if _bracketed(text):  # a list, or prose in brackets: never cut to its first word
        return _list_default(text)
    if container := _json_object(text):  # {"a": 1}
        return container
    text = VALUE_END.split(text, maxsplit=1)[0]  # the value ends where a clause starts: "none, unless set"
    words = text.rstrip(".").split()
    if not words:
        return None
    if words == ["*"]:
        return "*"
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


NEXT_ATTRIBUTE = re.compile(r",\s*(?=[\w ]+:)")


def extract_defaults(md: str | list[Line]) -> list[tuple[str, str]]:
    """(property path, concrete default) pairs. Descriptive defaults are skipped.

    A default is read from the property's own line, or from a `**Default:** …` line
    under it."""
    out = []
    current = None
    for line in page_lines(md) if isinstance(md, str) else md:
        if line.kind == "heading":
            current = None  # a heading ends the previous property's scope
            continue
        solid = line.solid
        if prop := _property(line):
            current = _path(prop[0])
            stated = (d := DEFAULT.search(prop[1])) and d.group(1)
        elif current and solid and solid[0].bold and solid[0].kind == "text" \
                and solid[0].content.strip().lower() == "default:":
            stated = line.after(1).strip()
        else:
            stated = None
        # A REST field's parentheses can go on after the default: "default: 50, max: 100".
        value = _concrete_default(NEXT_ATTRIBUTE.split(stated, maxsplit=1)[0]) if stated else None
        if value:
            out.append((current, value))
    return out


def _word(token: str) -> re.Pattern:
    """`token` as a whole word; a number doesn't match inside a longer one (`0` in `0.5` or `10.0`)."""
    return re.compile(rf"(?<![\w\-])(?<!\d\.){re.escape(token)}{WORD_END}")


DEFAULT_PHRASE = re.compile(r"\bdefaults?(?:\s+(?:to|is))?[\s:=*]*", re.I)
# Values compared without case.
CASELESS = {"true", "false", "null", "none"}
# Words after a stated default that annotate it rather than add to it: "PCMU, optional".
NOTE_WORDS = {"optional", "required", "recommended", "deprecated", "nullable", "unset", "read-only"}
# Words that join a default to a second value: "PCMU and PCMA", "60 to 120".
JOINERS = {"and", "or", "to", "then", "through", "plus"}
# What follows a word that stands alone as a list item: a comma, ";", a parenthesis, a
# description, a joining word, or the end.
ITEM_END = re.compile(rf"[`'\"\]]*\s*(?:,|;|\)|\(|\s[—–-]\s|\s(?:{'|'.join(sorted(JOINERS))})\b|$)")
# The next word after a stated default: past a comma (group 1), and past spaces, dashes,
# ellipses and opening quotes, so 60–120 and PCMU ... PCMA reach the second value.
NEXT_WORD = re.compile(r"(\s*,)?[\s—–….\-]*[`'\"\[]*([^\s,;:()\]`'\"—–…]+)")
# Where a description starts after a value on a condensed line: " — ", "; ", " (".
DESCRIPTION_START = re.compile(r"\s[—–-]\s|;|\s\(")


def _scan(text: str):
    """(index, character, depth) for each character of `text` outside quotes, where depth is
    the number of brackets and braces open around it."""
    depth, quote = 0, ""
    for i, ch in enumerate(text):
        if quote:
            quote = "" if ch == quote else quote
            continue
        if ch in "\"'":
            quote = ch
            continue
        if ch in "]}":
            depth -= 1
        yield i, ch, depth
        if ch in "[{":
            depth += 1


def _bracketed(text: str) -> str | None:
    """The bracketed list `text` starts with, up to its matching "]": [a, [b, c]]."""
    if not text.startswith("["):
        return None
    return next((text[:i + 1] for i, ch, depth in _scan(text) if ch == "]" and depth == 0), None)


def _top_level_spans(text: str) -> list[tuple[int, int]]:
    """Where the parts of `text` are, split at commas that aren't inside brackets, braces or quotes."""
    cuts = [i for i, ch, depth in _scan(text) if ch == "," and depth == 0]
    return list(zip([0, *(c + 1 for c in cuts)], [*cuts, len(text)]))


def _top_level(text: str) -> list[str]:
    """`text` split at the commas that aren't inside brackets, braces or quotes."""
    return [text[a:b] for a, b in _top_level_spans(text)]


def _unquote(token: str) -> str:
    """A list item without the backticks, quotes or parentheses around it."""
    return token.strip().strip("`'\"()").strip()


def _norm(item: str) -> str:
    """A list item as compared: unquoted, a nested list item by item. Case matters, except in
    true, false, null and none."""
    item = _unquote(item)
    if _bracketed(item) == item and item:
        return "[" + ",".join(_norm(p) for p in _top_level(item[1:-1]) if p.strip()) + "]"
    item = _unquote(item.rstrip(".;"))
    if not item:
        return '""'  # an empty string is an item: [[""]] isn't [[]]
    lowered = item.lower()
    return lowered if lowered in CASELESS else item


def _items(text: str) -> list[str]:
    """The items of a list default as compared: [PCMU, "PCMA"] gives pcmu, pcma, and
    [[1,2],[3]] gives [1,2], [3]."""
    inner = text.strip().strip("`")
    if listed := _bracketed(inner):
        inner = listed[1:-1]
    return [_norm(p) for p in _top_level(inner) if p.strip()]  # [""] has one item, [ ] none


def _list_default(text: str) -> str | None:
    """The list a source default starts with: ['ended'], [PCMU, PCMA], [US English, UK
    English]. An empty list is "[]". A list of empty strings, [""], and prose in brackets, a
    single unquoted item of several words such as [see below], are not lists to check."""
    listed = _bracketed(text)
    if not listed:
        return None
    parts = [p.strip() for p in _top_level(listed[1:-1]) if p.strip()]
    if not parts:
        return "[]"  # nothing between the brackets: an empty list, to check
    if not any(_unquote(p) for p in parts):
        return None  # only empty strings, [""]: nothing a condensed line can state
    if len(parts) == 1 and parts[0] == _unquote(parts[0]) and len(parts[0].split()) > 1:
        return None  # one unquoted item of several words: prose in brackets
    return listed


def _ends_cleanly(after: str, known: set[str], shape: str) -> bool:
    """Whether a stated default ends where the value ends, given the text right after it.

    The next character must be a space, a closing quote, backtick, bracket or parenthesis,
    or , ; . : followed by a space or the end of the line, so PCMU.wideband, PCMU#2 and
    *.example don't state PCMU or *; a dash, ellipsis, ? or ! may follow directly. Then the
    default must not run on into a second value (see _second_value). Prose, notes such as
    "optional", and parentheticals such as "14400 (4 hours)" may follow. `shape` is the
    default's _shape, or "" when a second value can't be told by shape (true, false…)."""
    def separator(text: str) -> bool:
        return (not text or text[0].isspace() or text[0] in "—–…?!"
                or (text[0] in ",;.:" and (len(text) == 1 or text[1].isspace())))
    rest = after.lstrip("`'\")]")
    if not separator(rest):
        return False
    if rest[:1] in (";", ":") or rest[:2] == ". " or rest == "." or rest.lstrip().startswith("(") \
            or DESCRIPTION_START.match(rest):
        return True  # a new clause or sentence, a note in parentheses, or a description: "30 — 0 disables"
    return not _second_value(rest, known, shape)


def _second_value(rest: str, known: set[str], shape: str) -> bool:
    """Whether the text after a stated default gives another value. The next word is one when
    it's a number after a number (50, 100; 60–120); a value the page lists, after a comma or
    joining word or standing alone (PCMU, PCMA; both or inbound; PCMU ... PCMA); or, where
    the page lists none, a word shaped like the default after a comma or joining word and
    standing alone (ended, answered; PCMU and PCMA; en-US, en-GB), or another of true, false,
    null and none after one of them (false, true). A lone note after a space ("false only")
    or a listed word inside prose ("0 both ways") isn't."""
    following = NEXT_WORD.match(rest)
    joined = bool(following) and following.group(2).lower() in JOINERS
    if joined:  # "PCMU and PCMA", "60 to 120": the word after the joining word
        following = NEXT_WORD.match(rest, following.end())
    if not following:
        return False
    word = following.group(2).rstrip(".")
    if not word or word.lower() in NOTE_WORDS:
        return False
    linked = joined or bool(following.group(1))
    alone = bool(ITEM_END.match(rest, following.end()))
    if shape == "number" and NUMBER.fullmatch(word):
        return True
    if word.lower() in known and (linked or alone):
        return True
    if not shape:  # true, false, null, none: only another of them is a second value
        return linked and word.lower() in CASELESS
    return linked and alone and _shape(word) == shape


def _stated_items(line: str) -> list[tuple[list[str], str]]:
    """The ways a condensed line can be read as giving a list after the word "default", each
    with the text that follows it: a bracketed list; the comma-separated items up to a
    description (" — ", "; ", " ("); a run of one-word items, where a first item followed by
    prose counts on its own ("default 60 seconds" gives 60); or the whole value as one item
    ("default 1,000")."""
    out = []
    for m in DEFAULT_PHRASE.finditer(line):
        rest = line[m.end():].lstrip("`")
        if listed := _bracketed(rest):
            out.append((_items(listed), rest[len(listed):]))
            continue
        description = DESCRIPTION_START.search(rest)
        value = rest[:description.start()] if description else rest
        spans = [(a, b) for a, b in _top_level_spans(value) if _unquote(value[a:b])]
        run, run_end = [], 0
        for k, (a, b) in enumerate(spans):
            words = list(re.finditer(r"\S+", value[a:b]))
            if (k and len(words) > 1) or _unquote(words[0].group()).lower() in NOTE_WORDS:
                break  # "ended, which covers…" or "ended, optional": not another item
            run.append(_norm(words[0].group()))
            run_end = a + words[0].end()
            if len(words) > 1:
                break
        readings = [([_norm(value[a:b]) for a, b in spans], rest[len(value):]), (run, rest[run_end:])]
        if len(spans) > 1:
            readings.append(([_norm(value)], rest[len(value):]))  # one item with a comma in it: "default 1,000"
        out += [(items, after) for items, after in readings if items]
    return out


def _default_matcher(value: str, known: set[str]):
    """A test for whether a condensed line gives `value` as the default: "default 60",
    "(default: `60`)", "defaults to 60". A list default must give the same items in order,
    however they're quoted or bracketed; an empty list must be written `[]`. Case matters,
    except in true, false, null and none. Spacing inside other values may differ, but the
    words of a phrase stay separate words. Either way the stated value must end where the
    default does (see _ends_cleanly); `known` holds the page's values, lowercased."""
    if value.lstrip().startswith("["):
        items = _items(value)
        shape = _shape(items[-1]) if items and items[-1] not in CASELESS else ""
        return lambda line: any(got == items and _ends_cleanly(after, known, shape)
                                for got, after in _stated_items(line))
    is_object = value.startswith("{")  # only a JSON object default starts with "{"
    literal = (r"\s*" if is_object else r"\s+").join(map(re.escape, value.split()))
    if value.lower() in CASELESS:
        literal = rf"(?i:{literal})"
    pattern = re.compile(rf"(?i:{DEFAULT_PHRASE.pattern})[\[(`'\"]*{literal}")
    shape = "" if value.lower() in CASELESS else _shape(value)
    return lambda line: any(_ends_cleanly(line[m.end():], known, shape) for m in pattern.finditer(line))


def _shape(token: str) -> str:
    """What kind of token a value is: 30 and 60 are numbers, PCMU and PCMA capitals, ended and
    answered lowercase."""
    if NUMBER.fullmatch(token):
        return "number"
    return "upper" if token.isupper() else "lower" if token.islower() else "mixed"


def _endpoint(token: str) -> re.Pattern:
    """`GET /a`, also written with a host (`GET https://{Your_Space_Name}.signalwire.com/a`),
    but not matching inside `GET /a/{id}`."""
    verb, path = token.split(" ", 1)
    return re.compile(rf"(?<![\w\-]){verb}\s+(?:https?://[^\s/]+)?{re.escape(path)}(?![\w\-/{{])")


def _is_suffix(short: str, path: str) -> bool:
    """`short` names `path` by its last segments: `timeout` and `parallel.timeout` name
    `connect.parallel.timeout`; `b.id` doesn't name `a.id`."""
    return path == short or path.endswith("." + short)


def _default_holders(path: str, lines: list[Line]) -> list[str]:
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
        src_lines = page_lines(src)
        ids, src_defaults = extract_identifiers(src_lines), extract_defaults(src_lines)
        if not any(ids.values()) and not src_defaults:
            report.unchecked.append(name)
        for k, v in ids.items():
            wanted[k] |= v
        defaults |= set(src_defaults)

    lines = page_lines(condensed)
    spans = [s for l in lines for s in l.spans]
    prose = strip_boilerplate(condensed)  # endpoints and status codes count anywhere, examples too
    for kind, tokens in wanted.items():
        if kind in ("fields", "values"):
            report.missing[kind] = {t for t in tokens if not any(map(_word(t).search, spans))}
        elif kind == "endpoints":
            report.missing[kind] = {t for t in tokens if not _endpoint(t).search(prose)}
        else:
            report.missing[kind] = {t for t in tokens if not _word(t).search(prose)}

    known = {v.lower() for v in wanted["values"]}  # the pages' values: another list item, not prose
    for name, value in sorted(defaults):
        holders = _default_holders(name, lines)
        if not any(map(_default_matcher(value, known), holders)):  # no holder: only in an example, or nowhere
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
        try:
            path.write_text(stamp_freshness(path.read_text(), a.day))
        except ValueError as e:
            sys.exit(f"stamp: {e}")
    elif a.cmd == "tokens":
        for name in a.files:
            print(f"{approx_tokens(Path(name).read_text()):>7}  {name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
