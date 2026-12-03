#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11"
# dependencies = ["pytest", "markdown-it-py>=3"]
# ///
import io
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
import docs_mirror as dm

SWML_PAGE = """\
> This page is for SWML.

> Fetch clean Markdown by appending `.md` to any page URL under https://signalwire.com/docs or requesting it.

# connect

**`connect.to`** `string` — required

Single destination to dial.

---

**`connect.timeout`** `integer` — default: 60 seconds

---

**`connect.call_state_events`** `string[]` — default: \\['ended']

Allowed event names are `created`, `ringing`, `answered`, and `ended`.

---

**`connect.encryption`** `string` — default: optional

The encryption method. Possible values: `mandatory`, `optional`, `forbidden`.

---

**`connect.codecs`** `string` — default: Based on SignalWire settings

---

**`convo[].role`** `string` — required

The role. Valid values:

* `user` - A human.
* `assistant` - The agent.

```yaml
- connect:
    to: "+15551234567"
```
"""

REST_PAGE = """\
> This page is for APIs.

# Create queue

POST https://%7BYour_Space_Name%7D.signalwire.com/api/relay/rest/queues
Content-Type: application/json

## Request

- `name` (string, required) — The name of the queue.
- `max_size` (integer, optional, nullable) — Maximum callers.

## Response

### 201

## Errors

### 400 Bad Request Error

- `error` (enum, required)
  - Allowed values: `Internal Server Error`
- `direction` (enum, required) — The direction.
  - Allowed values: `inbound`, `outbound`
"""


def test_strip_boilerplate_removes_page_preamble():
    out = dm.strip_boilerplate(SWML_PAGE)
    assert "This page is for" not in out
    assert "Fetch clean Markdown" not in out
    assert out.lstrip().startswith("# connect")


def test_extract_swml_properties_as_leaf_names():
    ids = dm.extract_identifiers(SWML_PAGE)
    assert {"to", "timeout", "call_state_events", "encryption", "role"} <= ids["fields"]


def test_extract_rest_fields():
    ids = dm.extract_identifiers(REST_PAGE)
    assert {"name", "max_size", "direction"} <= ids["fields"]


def test_extract_enum_values_inline_and_bulleted():
    ids = dm.extract_identifiers(SWML_PAGE)
    assert {"created", "ringing", "answered", "ended"} <= ids["values"]
    assert {"mandatory", "optional", "forbidden"} <= ids["values"]
    assert {"user", "assistant"} <= ids["values"]


def test_extract_rest_allowed_values():
    ids = dm.extract_identifiers(REST_PAGE)
    assert {"inbound", "outbound"} <= ids["values"]


def test_multiword_values_are_ignored():
    ids = dm.extract_identifiers(REST_PAGE)
    assert "Internal Server Error" not in ids["values"]


def test_extract_endpoint_paths():
    ids = dm.extract_identifiers(REST_PAGE)
    assert ids["endpoints"] == {"POST /api/relay/rest/queues"}


def test_extract_status_codes():
    ids = dm.extract_identifiers(REST_PAGE)
    assert ids["status"] == {"201", "400"}


def test_coverage_reports_missing_status_code():
    condensed = "POST /api/relay/rest/queues `name` `max_size` `error` `direction` inbound outbound 201\n"
    report = dm.coverage([REST_PAGE], condensed)
    assert report.missing["status"] == {"400"}


def test_code_blocks_are_not_scanned():
    ids = dm.extract_identifiers(SWML_PAGE)
    assert "+15551234567" not in ids["values"]


def test_extract_defaults_keeps_only_concrete_values():
    defaults = dict(dm.extract_defaults(SWML_PAGE))
    assert defaults["connect.timeout"] == "60"
    assert defaults["connect.call_state_events"] == "['ended']"
    assert defaults["connect.encryption"] == "optional"
    assert "connect.codecs" not in defaults  # "Based on SignalWire settings" is not a value


def test_coverage_passes_when_everything_present():
    condensed = """\
# connect
- `to` string, required
- `timeout` int, default 60
- `call_state_events` string[], default [ended]; values: `created`, `ringing`, `answered`, `ended`
- `encryption` default optional; `mandatory` | `optional` | `forbidden`
- `codecs` default from settings
- `convo[].role` `user` | `assistant`
"""
    report = dm.coverage([SWML_PAGE], condensed)
    assert report.ok, report.render()


def test_coverage_reports_missing_field_and_value():
    condensed = "- `to` string\n- `timeout` default 60\n- encryption: optional, mandatory\n"
    report = dm.coverage([SWML_PAGE], condensed)
    assert not report.ok
    assert "call_state_events" in report.missing["fields"]
    assert "forbidden" in report.missing["values"]


def test_coverage_reports_wrong_default():
    condensed = """\
- `to`
- `timeout` default 30
- `call_state_events` default ended; created ringing answered ended
- `encryption` default optional; mandatory forbidden
- `codecs`
- `role` user assistant
"""
    report = dm.coverage([SWML_PAGE], condensed)
    assert ("connect.timeout", "60") in report.bad_defaults
    assert report.missing["fields"] == set()


def test_coverage_matches_whole_words_only():
    condensed = "- `max_size_limit`\n"
    report = dm.coverage([REST_PAGE], condensed)
    assert "max_size" in report.missing["fields"]


def test_coverage_across_multiple_sources():
    other = REST_PAGE.replace("POST", "DELETE").replace("/queues", "/queues/{id}")
    condensed = """\
POST /api/relay/rest/queues ; DELETE /api/relay/rest/queues/{id} ; 201, 400
`name` `max_size` `error` `direction` `inbound` `outbound`
"""
    report = dm.coverage([REST_PAGE, other], condensed)
    assert report.ok, report.render()


def test_sha256_is_stable_and_ignores_boilerplate():
    a = dm.content_hash(SWML_PAGE)
    b = dm.content_hash(SWML_PAGE.replace("This page is for SWML.", "This page is for X."))
    assert a == b
    assert a != dm.content_hash(SWML_PAGE + "\nnew line")


def test_changed_pages():
    manifest = {"u1": {"sha256": "aaa"}, "u2": {"sha256": "bbb"}}
    fresh = {"u1": "aaa", "u2": "ccc", "u3": "ddd"}
    assert dm.changed_pages(manifest, fresh) == {"changed": ["u2"], "new": ["u3"], "removed": [], "gone": [], "moved": {}, "errors": {}}


def test_changed_pages_reports_removed():
    assert dm.changed_pages({"u1": {"sha256": "a"}}, {})["removed"] == ["u1"]


def test_stamp_freshness_replaces_existing_line():
    skill = "# SignalWire\n\nBundled docs verified against live docs: 2026-01-01\n\nmore\n"
    out = dm.stamp_freshness(skill, "2026-11-13")
    assert "verified against live docs: 2026-11-13" in out
    assert "2026-01-01" not in out


def test_stamp_freshness_requires_marker():
    with pytest.raises(ValueError):
        dm.stamp_freshness("# SignalWire\n", "2026-11-13")


PARAMS_PAGE = """\
**`params.direction`** `string` — default: the natural direction of the call

---

**`params.app_name`** `string` — default: swml app

---

**`params.eleven_labs_stability`** `number` — deprecated, default: 0.75

---

**`params.interrupt_prompt`** `string`

Prompt used on interruption.

**Default:** stop

---

**`params.enable_turn_detection`** `string` — default: both

How the turn ends.

* `both` — Use both signals.
* `punct_only` — Punctuation alone.

| Value | Meaning |
|---|---|
| `spell` | Spelled input |
| `veto` | Veto token |
"""


def test_bulleted_and_table_values_without_trigger_phrase():
    ids = dm.extract_identifiers(PARAMS_PAGE)
    assert {"both", "punct_only", "spell", "veto"} <= ids["values"]


def test_table_header_cells_are_not_values():
    ids = dm.extract_identifiers(PARAMS_PAGE)
    assert "Value" not in ids["values"]


def test_deprecated_default_and_separate_default_line():
    defaults = dict(dm.extract_defaults(PARAMS_PAGE))
    assert defaults["params.eleven_labs_stability"] == "0.75"
    assert defaults["params.interrupt_prompt"] == "stop"


def test_short_literal_phrase_default_is_checked():
    defaults = dict(dm.extract_defaults(PARAMS_PAGE))
    assert defaults["params.app_name"] == "swml app"
    assert "params.direction" not in defaults  # long descriptive default stays manual


def test_field_must_appear_in_code_span():
    condensed = "Calls in that direction are skipped.\n- `app_name` default swml app\n"
    report = dm.coverage([PARAMS_PAGE], condensed)
    assert "direction" in report.missing["fields"]
    assert "app_name" not in report.missing["fields"]


def test_field_inside_dotted_code_span_counts():
    report = dm.coverage([SWML_PAGE], "- `convo[].role` user assistant\n")
    assert "role" not in report.missing["fields"]


def test_default_must_be_on_a_line_naming_field_in_code():
    condensed = "- `app_name` string, default swml\nThe app name swml app is used.\n"
    report = dm.coverage([PARAMS_PAGE], condensed)
    assert ("params.app_name", "swml app") in report.bad_defaults



def test_bold_variable_names_are_fields():
    page = "## Variables\n\n**connect_result:** `connected` or `failed`.\n"
    assert "connect_result" in dm.extract_identifiers(page)["fields"]



def test_code_fences_do_not_break_span_matching():
    condensed = "```yaml\n- connect:\n    to: x\n```\n- `app_name` default swml app\n- `direction`\n- `eleven_labs_stability` default 0.75\n- `interrupt_prompt` default stop\n- `enable_turn_detection` default both\n"
    report = dm.coverage([PARAMS_PAGE], condensed)
    assert report.missing["fields"] == set(), report.render()


def test_field_only_in_a_fenced_example_is_missing():
    condensed = "```yaml\napp_name: x\n```\n"
    report = dm.coverage([PARAMS_PAGE], condensed)
    assert "app_name" in report.missing["fields"]



def test_stamp_freshness_replaces_never():
    skill = "<!-- Bundled docs verified against live docs: never -->\n"
    assert dm.stamp_freshness(skill, "2026-11-20") == "<!-- Bundled docs verified against live docs: 2026-11-20 -->\n"


def test_read_url_list_skips_comments_and_blanks():
    text = "# SWML\nhttps://a.example/x.md\n\n  https://a.example/y.md  \n# skipped below\n"
    assert dm.read_url_list(text) == ["https://a.example/x.md", "https://a.example/y.md"]


def _fake_fetch(monkeypatch, pages):
    monkeypatch.setattr(dm, "fetch", lambda url: pages[url])


def _http_error(url, code):
    return dm.urllib.error.HTTPError(url, code, "err", {}, None)


def test_fetch_writes_cache_only(tmp_path, monkeypatch):
    url = "https://signalwire.com/docs/swml/reference/calling/connect.md"
    _fake_fetch(monkeypatch, {url: SWML_PAGE})
    out = tmp_path / "cache"
    assert dm.main(["fetch", "--out", str(out), url]) == 0
    assert (out / "swml/reference/calling/connect.md").read_text() == SWML_PAGE
    assert not (out / "manifest.json").exists()


def test_record_writes_hash_of_cached_copy(tmp_path, monkeypatch):
    url = "https://signalwire.com/docs/swml/reference/calling/connect.md"
    _fake_fetch(monkeypatch, {url: SWML_PAGE})
    cache = tmp_path / "cache"
    dm.main(["fetch", "--out", str(cache), url])
    _fake_fetch(monkeypatch, {url: SWML_PAGE + "\nchanged since\n"})  # record must not refetch
    manifest = tmp_path / "manifest.json"
    assert dm.main(["record", "--cache", str(cache), "--manifest", str(manifest), url]) == 0
    entry = json.loads(manifest.read_text())[url]
    assert entry["sha256"] == dm.content_hash(SWML_PAGE)
    assert entry["path"] == "swml/reference/calling/connect.md"


def test_record_refuses_a_page_that_was_not_fetched(tmp_path):
    with pytest.raises(SystemExit):
        dm.main(["record", "--cache", str(tmp_path), "--manifest", str(tmp_path / "m.json"),
                 "https://signalwire.com/docs/never-fetched.md"])
    assert not (tmp_path / "m.json").exists()


def test_fetch_and_check_read_urls_file(tmp_path, monkeypatch, capsys):
    a, b = "https://signalwire.com/docs/a.md", "https://signalwire.com/docs/b.md"
    _fake_fetch(monkeypatch, {a: "# a\n", b: "# b\n"})
    urls = tmp_path / "pages.txt"
    urls.write_text(f"# group\n{a}\n{b}\n")
    manifest, cache = tmp_path / "manifest.json", tmp_path / "cache"
    dm.main(["fetch", "--out", str(cache), "--urls-file", str(urls)])
    dm.main(["record", "--cache", str(cache), "--manifest", str(manifest), "--urls-file", str(urls)])
    assert set(json.loads(manifest.read_text())) == {a, b}

    _fake_fetch(monkeypatch, {a: "# a\n", b: "# b changed\n"})
    capsys.readouterr()
    dm.main(["check", "--manifest", str(manifest), "--urls-file", str(urls)])
    assert json.loads(capsys.readouterr().out)["changed"] == [b]



def test_check_reads_several_urls_files(tmp_path, monkeypatch, capsys):
    """pages.txt and watch.txt share one manifest, so check must see both lists."""
    ref, guide = "https://signalwire.com/docs/swml/reference/a.md", "https://signalwire.com/docs/platform/b.md"
    _fake_fetch(monkeypatch, {ref: "# a\n", guide: "# b\n"})
    pages, watch = tmp_path / "pages.txt", tmp_path / "watch.txt"
    pages.write_text(f"{ref}\n")
    watch.write_text(f"{guide}\n")
    manifest, cache = tmp_path / "manifest.json", tmp_path / "cache"
    lists = ["--urls-file", str(pages), "--urls-file", str(watch)]
    dm.main(["fetch", "--out", str(cache), *lists])
    dm.main(["record", "--cache", str(cache), "--manifest", str(manifest), *lists])
    assert set(json.loads(manifest.read_text())) == {ref, guide}

    _fake_fetch(monkeypatch, {ref: "# a\n", guide: "# b changed\n"})
    capsys.readouterr()
    dm.main(["check", "--manifest", str(manifest), "--urls-file", str(pages), "--urls-file", str(watch)])
    report = json.loads(capsys.readouterr().out)
    assert report == {"changed": [guide], "new": [], "removed": [], "gone": [], "moved": {}, "errors": {}}


def test_check_reports_404_page_as_removed(tmp_path, monkeypatch, capsys):
    gone = "https://signalwire.com/docs/gone.md"

    def fetch(url):
        raise _http_error(url, 404)

    monkeypatch.setattr(dm, "fetch", fetch)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({gone: {"sha256": "x"}}))
    capsys.readouterr()
    dm.main(["check", "--manifest", str(manifest), gone])
    assert json.loads(capsys.readouterr().out)["removed"] == [gone]



def test_coverage_catches_dropped_list_endpoint_when_get_by_id_remains():
    source = "GET https://example.signalwire.com/api/q\n\nGET https://example.signalwire.com/api/q/{id}\n"
    endpoints = dm.extract_identifiers(source)["endpoints"]
    condensed = "".join(f"- `GET {e.split()[1].split('/api')[0]}/api/q/{{id}}`\n" for e in endpoints)
    report = dm.coverage([source], condensed)
    assert not report.ok
    assert any("/api/q" in e and "{id}" not in e for e in report.missing["endpoints"])


def test_default_line_after_a_heading_is_not_filed_under_an_earlier_property():
    source = (
        "**`a`** `int` default: 5\n\n"
        "## Response\n\n"
        "- `limit` (integer)\n"
        "**Default:** 50\n"
    )
    assert ("a", "50") not in dm.extract_defaults(source)


def test_default_line_after_a_rest_field_is_not_filed_under_an_earlier_property():
    source = "**`a`** `int` default: 5\n- `limit` (integer)\n**Default:** 50\n"
    assert ("a", "50") not in dm.extract_defaults(source)


@pytest.mark.parametrize("day", ["2026-1-5", "yesterday", "2026-13-01", "20260105"])
def test_stamp_rejects_a_malformed_date(day):
    with pytest.raises(ValueError):
        dm.stamp_freshness("Bundled docs verified against live docs: never\n", day)


def test_check_without_manifest_reports_every_page_as_new(tmp_path, monkeypatch, capsys):
    a = "https://signalwire.com/docs/a.md"
    _fake_fetch(monkeypatch, {a: "# a\n"})
    capsys.readouterr()
    assert dm.main(["check", "--manifest", str(tmp_path / "missing.json"), a]) == 0
    assert json.loads(capsys.readouterr().out)["new"] == [a]


def test_check_reports_transient_error_and_keeps_going(tmp_path, monkeypatch, capsys):
    ok, flaky = "https://signalwire.com/docs/ok.md", "https://signalwire.com/docs/flaky.md"
    monkeypatch.setattr(dm, "RETRY_DELAY", 0)

    def fetch(url):
        if url == flaky:
            raise _http_error(url, 503)
        return "# ok changed\n"

    monkeypatch.setattr(dm, "fetch", fetch)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({ok: {"sha256": "x"}, flaky: {"sha256": "y"}}))
    capsys.readouterr()
    dm.main(["check", "--manifest", str(manifest), ok, flaky])
    report = json.loads(capsys.readouterr().out)
    assert report["changed"] == [ok]
    assert list(report["errors"]) == [flaky]
    assert report["removed"] == []  # a page that failed to load is not a removed page


def test_fetch_retries_a_transient_error_once(monkeypatch):
    monkeypatch.setattr(dm, "RETRY_DELAY", 0)
    calls = []

    def get(u):
        calls.append(u)
        if len(calls) == 1:
            raise TimeoutError("timed out")
        return "# a\n"

    monkeypatch.setattr(dm, "_get", get)
    assert dm.fetch("https://signalwire.com/docs/a.md") == "# a\n"
    assert len(calls) == 2


def test_fetch_does_not_retry_a_404(monkeypatch):
    calls = []

    def get(u):
        calls.append(u)
        raise _http_error(u, 404)

    monkeypatch.setattr(dm, "_get", get)
    with pytest.raises(dm.urllib.error.HTTPError):
        dm.fetch("https://signalwire.com/docs/a.md")
    assert len(calls) == 1


def test_check_reports_unknown_404_as_gone(tmp_path, monkeypatch, capsys):
    typo = "https://signalwire.com/docs/tpyo.md"

    def fetch(url):
        raise _http_error(url, 404)

    monkeypatch.setattr(dm, "fetch", fetch)
    manifest = tmp_path / "manifest.json"
    manifest.write_text("{}")
    capsys.readouterr()
    dm.main(["check", "--manifest", str(manifest), typo])
    report = json.loads(capsys.readouterr().out)
    assert report["gone"] == [typo]
    assert report["new"] == [] and report["removed"] == []


class _Response(io.BytesIO):
    def __init__(self, body: bytes, url: str):
        super().__init__(body)
        self.url = url

    def geturl(self):
        return self.url


def _serve(monkeypatch, body: bytes, final_url: str | None = None):
    monkeypatch.setattr(dm.urllib.request, "urlopen", lambda req, timeout: _Response(body, final_url or req.full_url))


def test_fetch_treats_soft_404_page_as_404(monkeypatch):
    _serve(monkeypatch, b"# Page Not Found\n\nThis page does not exist.\n\n## Similar pages\n")
    with pytest.raises(dm.urllib.error.HTTPError) as e:
        dm._get("https://signalwire.com/docs/swml/reference/no-such-page.md")
    assert e.value.code == 404


def test_check_reports_redirected_page_as_moved(tmp_path, monkeypatch, capsys):
    old, new = "https://signalwire.com/docs/old.md", "https://signalwire.com/docs/new.md"
    _serve(monkeypatch, b"# page\n", final_url=new)
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({old: {"sha256": "x"}}))
    capsys.readouterr()
    dm.main(["check", "--manifest", str(manifest), old])
    report = json.loads(capsys.readouterr().out)
    assert report["moved"] == {old: new}
    assert report["removed"] == [] and report["changed"] == []


def test_check_reports_malformed_url_as_error(tmp_path, capsys):
    bad = "signalwire.com/docs/no-scheme.md"
    capsys.readouterr()
    dm.main(["check", "--manifest", str(tmp_path / "m.json"), bad])
    assert list(json.loads(capsys.readouterr().out)["errors"]) == [bad]


def test_fetch_command_keeps_going_past_a_failure(tmp_path, monkeypatch, capsys):
    ok, bad = "https://signalwire.com/docs/ok.md", "https://signalwire.com/docs/bad.md"
    monkeypatch.setattr(dm, "RETRY_DELAY", 0)

    def fetch(url):
        if url == bad:
            raise _http_error(url, 503)
        return "# ok\n"

    monkeypatch.setattr(dm, "fetch", fetch)
    out = tmp_path / "cache"
    assert dm.main(["fetch", "--out", str(out), bad, ok]) == 1
    assert (out / "ok.md").read_text() == "# ok\n"
    assert bad in capsys.readouterr().err

def test_multiword_backticked_default_is_checked():
    page = "**`params.app_name`** `string` — default: `swml app`\n"
    assert dm.extract_defaults(page) == [("params.app_name", "swml app")]


def test_empty_string_default_is_not_checked():
    assert dm.extract_defaults('**`foo`** `string` — default: "" (empty string)\n') == []


def test_empty_array_default_with_a_note_is_the_array():
    assert dm.extract_defaults("**`foo`** `array` — default: [] (empty)\n") == [("foo", "[]")]


@pytest.mark.parametrize("default", ["`false` (when unset)", "false (when unset)"])
def test_literal_followed_by_a_parenthetical_is_the_default(default):
    assert dm.extract_defaults(f"**`foo`** `string` — default: {default}\n") == [("foo", "false")]


def test_error_without_a_message_counts_as_an_error_not_gone(monkeypatch):
    url = "https://signalwire.com/docs/a.md"
    monkeypatch.setattr(dm, "RETRY_DELAY", 0)

    def get(u):
        raise ConnectionResetError()

    monkeypatch.setattr(dm, "_get", get)
    result = dm.fetch_hashes([url])
    assert url in result["errors"] and not result["gone"]

def test_wrong_default_is_caught_when_another_line_mentions_the_right_value():
    source = "**`x.timeout`** `int` — default: 60\n"
    condensed = "- `timeout` int, default 30\n- `y` see `timeout` (60 is typical)\n"
    assert ("x.timeout", "60") in dm.coverage([source], condensed).bad_defaults


def test_defaults_to_counts_as_stating_a_default():
    source = "**`x.timeout`** `int` — default: 60\n"
    condensed = "- `timeout` int; defaults to 60\n- `retries` int, default 3; waits `timeout` between tries\n"
    assert dm.coverage([source], condensed).ok

def test_numeric_default_is_not_satisfied_by_a_longer_number():
    source = "**`ratio`** `number` — default: 0\n"
    assert ("ratio", "0") in dm.coverage([source], "- `ratio` number, default 0.5\n").bad_defaults
    assert ("ratio", "0") in dm.coverage([source], "- `ratio` number, default 10.0\n").bad_defaults
    assert dm.coverage([source], "- `ratio` number, default 0.\n").ok


def test_source_without_identifiers_is_flagged_as_unchecked():
    report = dm.coverage(["# A guide\n\nJust prose.\n", SWML_PAGE], "", names=["guide.md", "connect.md"])
    assert report.unchecked == ["guide.md"]
    assert "guide.md" in report.render()


def test_every_code_cell_in_a_table_row_is_a_value():
    page = "| Name | Voice ID |\n|---|---|\n| `Rachel` | `21m00Tcm4TlvDq8ikWAM` | A calm voice with `x y` |\n"
    values = dm.extract_identifiers(page)["values"]
    assert {"Rachel", "21m00Tcm4TlvDq8ikWAM"} <= values
    assert "x y" not in values


def test_prose_code_spans_after_a_trigger_are_not_all_values():
    page = (
        "Valid values are `\"all\"`, `languages[].params.similarity`, `1,000`, and `X-` prefixes; "
        "also `PCMU`.\n"
    )
    values = dm.extract_identifiers(page)["values"]
    assert {"all", "PCMU", "1,000"} <= values  # quotes are stripped; range bounds like `1,000` stay
    assert not {'"all"', "languages[].params.similarity", "X-"} & values


def test_default_on_the_wrong_sibling_is_caught():
    source = "**`a.id`** `string`\n\n**`b.id`** `string` — default: 7\n"
    condensed = "- `a.id` string, default 7\n- `b.id` string\n"
    report = dm.coverage([source], condensed)
    assert ("b.id", "7") in report.bad_defaults


def test_default_on_bare_leaf_line_counts_when_full_path_is_only_cross_referenced():
    source = "**`connect.codec`** `string` — default: PCMU\n"
    condensed = "- `codec` string, default PCMU\n- `serial[].codec` string — same values as `connect.codec`.\n"
    assert dm.coverage([source], condensed).ok

def test_list_prefixed_property_default_is_checked():
    page = "- **`foo`** `int` — default: 5\n"
    assert "foo" in dm.extract_identifiers(page)["fields"]
    assert dm.extract_defaults(page) == [("foo", "5")]


def test_bold_code_mention_in_prose_is_not_a_field():
    page = "Set **`connect.to`** `queue:` to send the caller to a queue.\n"
    assert "to" not in dm.extract_identifiers(page)["fields"]


def test_local_path_outside_docs_stays_relative():
    assert dm.local_path("https://signalwire.com/llms.txt") == "llms.txt.md"
    assert dm.local_path("https://signalwire.com/docs/swml/llms.txt") == "swml/llms.txt.md"



# Round 3 review

def test_rest_field_default_is_extracted():
    page = (
        "- `volume` (double, optional, default: 0) — Volume.\n"
        "- `direction` (enum, optional, default: listen)\n"
        "- `name` (string, required) — The name.\n"
    )
    assert sorted(dm.extract_defaults(page)) == [("direction", "listen"), ("volume", "0")]


def test_values_must_appear_in_code():
    source = "**`mode`** `string`\n\nPossible values: `all`, `none`, `both`\n"
    condensed = "- `mode` string, default all. Use for all/both/none cases\n"
    assert {"all", "none", "both"} <= dm.coverage([source], condensed).missing["values"]
    assert dm.coverage([source], "- `mode` string — values: `all` | `none` | `both`\n").ok


def test_default_stated_only_in_an_example_is_reported():
    source = "**`x.timeout`** `int` — default: 60\n\n**`x.retries`** `int` — default: 3\n"
    condensed = "```yaml\nx:\n  timeout: 10\n  retries: 5\n```\n"
    bad = dm.coverage([source], condensed).bad_defaults
    assert ("x.timeout", "60") in bad and ("x.retries", "3") in bad


def test_indented_fence_in_source_is_not_prose():
    page = "Example:\n\n   ```yaml\n   - **`fake.prop`** `string` — default: 9\n   ```\n"
    assert "prop" not in dm.extract_identifiers(page)["fields"]
    assert dm.extract_defaults(page) == []


def test_endpoint_written_with_host_counts():
    condensed = "POST https://{Your_Space_Name}.signalwire.com/api/relay/rest/queues\n"
    assert dm.coverage([REST_PAGE], condensed).missing["endpoints"] == set()


def test_capitalised_inline_default_is_extracted():
    assert dm.extract_defaults("**`x.timeout`** `int` — Default: 60\n") == [("x.timeout", "60")]


def test_placeholder_table_cells_are_not_values():
    page = "| Field | Value |\n|---|---|\n| Space | `<YOUR_SPACE>` |\n| Voice | `rachel` |\n"
    values = dm.extract_identifiers(page)["values"]
    assert "rachel" in values and "<YOUR_SPACE>" not in values


def test_property_own_line_wins_over_a_cross_reference():
    source = "**`x.timeout`** `int` — default: 60\n"
    condensed = "- `timeout` int, default 30\n- `y` int — by default waits `timeout` (60) then hangs up\n"
    assert ("x.timeout", "60") in dm.coverage([source], condensed).bad_defaults


@pytest.mark.parametrize("url", [
    "https://signalwire.com/docs/../../etc/passwd",
    "https://signalwire.com/docs/a.md?lang=py",
])
def test_local_path_rejects_unsafe_or_ambiguous_urls(url):
    with pytest.raises(dm.BadURL):
        dm.local_path(url)


def test_longer_fence_wraps_shorter_fences():
    text = "````md\n```yaml\nfoo: 1\n```\n````\n`bar`"
    assert dm.page_lines(text)[0].codes == ["bar"]
    assert dm.extract_identifiers("````md\n```yaml\n**`x`** `int`\n```\n````\n")["fields"] == set()


def test_unclosed_rest_parenthesis_does_not_hide_the_next_field():
    page = "- `name` (string, required — see note\n- `max_size` (int)\n"
    assert {"name", "max_size"} <= dm.extract_identifiers(page)["fields"]


def test_inline_triple_backtick_span_does_not_open_a_fence():
    page = "```js```\n\n**`x`** `int` — default: 5\n"
    assert dm.extract_defaults(page) == [("x", "5")]


@pytest.mark.parametrize("page", [
    "```yaml\nfoo: 1\n\n**`x`** `int` — default: 5\n",
    "```yaml\n**`x`** `int` — default: 5",  # no newline at the end of the page
])
def test_unclosed_fence_leaves_the_rest_as_prose(page):
    assert dm.extract_defaults(page) == [("x", "5")]


def test_own_line_without_a_default_is_not_rescued_by_a_cross_reference():
    source = "**`x.timeout`** `int` — default: 60\n"
    condensed = "- `timeout` int\n- `y` waits `timeout`, by default 60\n"
    assert ("x.timeout", "60") in dm.coverage([source], condensed).bad_defaults


def test_record_rejects_a_bad_url_cleanly(tmp_path):
    with pytest.raises(SystemExit) as e:
        dm.main(["record", "--cache", str(tmp_path), "--manifest", str(tmp_path / "m.json"),
                 "https://signalwire.com/docs/a.md?x=1"])
    assert "a.md?x=1" in str(e.value.code)


# Round 4 review

def test_every_entry_of_a_bare_bullet_list_is_a_value():
    page = "Supported codecs:\n- `PCMU`\n- `PCMA`\n- `OPUS`\n"
    assert {"PCMU", "PCMA", "OPUS"} <= dm.extract_identifiers(page)["values"]
    described = "- `A` — first\n- `B` — second\n- `C` — third\n"
    assert {"A", "B", "C"} <= dm.extract_identifiers(described)["values"]
    # A bare list with no trigger phrase is not a value list; none of it, not every other entry.
    assert not {"A", "B", "C"} & dm.extract_identifiers("- `A`\n- `B`\n- `C`\n")["values"]


def test_dotted_rest_field_is_a_field():
    page = "- `device.params.from_number` (string) — Caller.\n"
    assert "from_number" in dm.extract_identifiers(page)["fields"]


def test_non_ascii_url_is_an_error_not_a_crash(monkeypatch):
    ok = "https://signalwire.com/docs/a.md"
    _serve(monkeypatch, b"# a\n")
    result = dm.fetch_hashes(["https://signalwire.com/docs/café.md", ok])
    assert "https://signalwire.com/docs/café.md" in result["errors"] and ok in result["fresh"]


@pytest.mark.parametrize("cmd", [["check", "--manifest", "m.json"], ["fetch", "--out", "c"],
                                 ["record", "--cache", "c", "--manifest", "m.json"]])
def test_commands_refuse_an_empty_url_list(cmd, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)  # the relative paths in cmd must never land in the repo
    empty = tmp_path / "pages.txt"
    empty.write_text("# nothing here\n")
    with pytest.raises(SystemExit) as e:
        dm.main(cmd + ["--urls-file", str(empty)])
    assert e.value.code != 0


def test_rest_default_followed_by_more_attributes():
    page = "- `page_size` (integer, optional, default: 50, max: 100) — Page size.\n"
    assert dm.extract_defaults(page) == [("page_size", "50")]


def test_rest_default_keeps_a_grouped_number():
    assert dm.extract_defaults("- `limit` (integer, default: 1,000)\n") == [("limit", "1,000")]


def test_default_value_must_follow_the_word_default():
    source = "**`a.enabled`** `boolean` — default: true\n"
    condensed = "- `enabled` boolean, default false; set to true to enable\n"
    assert ("a.enabled", "true") in dm.coverage([source], condensed).bad_defaults
    for ok in ["- `enabled` boolean, default true\n", "- `enabled` boolean (default: `true`)\n",
               "- `enabled` boolean; defaults to true\n", "- `enabled` boolean, default [true]\n"]:
        assert dm.coverage([source], ok).ok, ok


def test_type_cells_in_a_parameter_table_are_not_values():
    page = "| Name | Type | Default |\n|---|---|---|\n| `name` | `string` | |\n| `size` | `integer` | |\n| `mode` | `string` | `fast` |\n"
    values = dm.extract_identifiers(page)["values"]
    assert not {"string", "integer"} & values
    assert "fast" in values
    # Only the column headed Type is skipped; a type-like word elsewhere is still a value.
    assert "null" in dm.extract_identifiers("| Value | Meaning |\n|---|---|\n| `null` | unset |\n")["values"]


def test_crlf_page_is_normalised(monkeypatch):
    _serve(monkeypatch, b"# Page Not Found\r\n\r\nThis page does not exist.\r\n")
    with pytest.raises(dm.urllib.error.HTTPError):
        dm._get("https://signalwire.com/docs/x.md")
    _serve(monkeypatch, b"# a\r\nline\r\n")
    assert dm._get("https://signalwire.com/docs/a.md") == "# a\nline\n"


def test_coverage_refuses_mismatched_names():
    with pytest.raises(ValueError):
        dm.coverage([SWML_PAGE, REST_PAGE], "", names=["one.md"])


def test_numeric_bullets_with_a_note_are_not_fields():
    page = "- `1.0` (normal)\n- `200` (OK)\n"
    assert not {"0", "1.0", "200"} & dm.extract_identifiers(page)["fields"]


def test_bold_default_moved_onto_the_parameter_line_counts():
    source = "**`a.timeout`** `integer` — default: 60\n"
    assert dm.coverage([source], "- `timeout` integer, **Default:** `60`\n").ok


# Round 5 review

@pytest.mark.parametrize("default, value", [
    ("spell,number", "spell,number"),
    ("`bar`. Only used when x.", "bar"),
    ("none, unless set", "none"),
])
def test_default_literal_with_comma_or_trailing_sentence(default, value):
    assert dm.extract_defaults(f"**`x`** `string` — default: {default}\n") == [("x", value)]


def test_nested_property_written_as_a_path_suffix():
    source = ("**`connect.timeout`** `int` — default: 60\n\n"
              "**`connect.parallel[].timeout`** `int` — default: 30\n")
    condensed = "- `timeout` int, default 60\n- `parallel[].timeout` int, default 30\n"
    assert dm.coverage([source], condensed).ok, dm.coverage([source], condensed).render()


def test_swapped_defaults_under_indented_parents_are_caught():
    source = ("**`connect.timeout`** `int` — default: 60\n\n"
              "**`parallel[].timeout`** `int` — default: 30\n")
    swapped = ("- `connect` object\n  - `timeout` int, default 30\n"
               "- `parallel[]` list\n  - `timeout` int, default 60\n")
    right = ("- `connect` object\n  - `timeout` int, default 60\n"
             "- `parallel[]` list\n  - `timeout` int, default 30\n")
    assert dm.coverage([source], swapped).bad_defaults
    assert dm.coverage([source], right).ok, dm.coverage([source], right).render()


def test_bare_source_property_matches_a_nested_condensed_line():
    source = "## Single\n\n**`timeout`** `int` — default: 60\n\n## Parallel\n\n**`timeout`** `int` — default: 30\n"
    condensed = "- `timeout` int, default 60\n- `parallel` object\n  - `timeout` int, default 30\n"
    assert dm.coverage([source], condensed).ok, dm.coverage([source], condensed).render()

def test_page_left_out_of_this_run_is_not_removed_while_still_listed(tmp_path, monkeypatch, capsys):
    ref, guide = "https://signalwire.com/docs/swml/reference/a.md", "https://signalwire.com/docs/platform/b.md"
    pages, watch = tmp_path / "pages.txt", tmp_path / "watch.txt"
    pages.write_text(f"{ref}\n")
    watch.write_text(f"{guide}\n")
    monkeypatch.setattr(dm, "LIST_FILES", [pages, watch])
    _fake_fetch(monkeypatch, {ref: "# a\n"})
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({ref: {"sha256": dm.content_hash("# a\n")}, guide: {"sha256": "x"}}))
    capsys.readouterr()
    dm.main(["check", "--manifest", str(manifest), "--urls-file", str(pages)])  # watch.txt forgotten
    assert json.loads(capsys.readouterr().out)["removed"] == []

    watch.write_text("")  # dropped from its list: now it is removed
    dm.main(["check", "--manifest", str(manifest), "--urls-file", str(pages)])
    assert json.loads(capsys.readouterr().out)["removed"] == [guide]


def test_tilde_fence_is_code():
    page = "~~~yaml\n**`x`** `int` — default: 5\n~~~\n"
    assert dm.extract_defaults(page) == []
    assert "x" not in dm.extract_identifiers(page)["fields"]


def test_soft_404_without_trailing_newline(monkeypatch):
    _serve(monkeypatch, b"# Page Not Found")
    with pytest.raises(dm.urllib.error.HTTPError):
        dm._get("https://signalwire.com/docs/x.md")


PILOT = Path(__file__).parent / "pilot"


def _pilot_pairs():
    for condensed in sorted((PILOT / "condensed").rglob("*.md")):
        rel = condensed.relative_to(PILOT / "condensed")
        single = PILOT / "source" / rel
        sources = [single] if single.exists() else sorted((PILOT / "source" / rel.with_suffix("")).glob("*.md"))
        yield pytest.param(condensed, sources, id=str(rel))


@pytest.mark.parametrize("condensed, sources", list(_pilot_pairs()))
def test_pilot_condensed_pages_pass_coverage(condensed, sources):
    """The pilot's verbatim sources are the check's regression fixtures."""
    assert sources
    report = dm.coverage([s.read_text() for s in sources], condensed.read_text(), [str(s) for s in sources])
    assert report.ok, report.render()


# Parser rewrite: forms the old line scanner read

def test_phrases_inside_a_source_table_row_are_read():
    page = "| Name | Type | Notes |\n|---|---|---|\n| `codec` | string | Allowed values: `PCMU`, `PCMA` |\n| **foo_bar:** x | y | z |\n"
    ids = dm.extract_identifiers(page)
    assert {"PCMU", "PCMA", "codec"} <= ids["values"]
    assert "foo_bar" in ids["fields"]


def test_content_inside_html_components_is_read():
    ids = dm.extract_identifiers("<Note>\nAllowed values: `a`, `b`\n</Note>\n")
    assert {"a", "b"} <= ids["values"]
    page = "<div>\n**`x`** `int` — default: 5\n</div>\n"
    assert "x" in dm.extract_identifiers(page)["fields"]
    assert dm.extract_defaults(page) == [("x", "5")]


def test_property_line_directly_above_a_rule_is_not_a_heading():
    page = "**`x`** `int` — default: 5\n---\n"
    assert "x" in dm.extract_identifiers(page)["fields"]
    assert dm.extract_defaults(page) == [("x", "5")]


def test_default_in_another_cell_of_a_condensed_table_row():
    source = "**`timeout`** `int` — default: 60\n"
    condensed = "| Name | Type | Default |\n|---|---|---|\n| `timeout` | int | default 60 |\n"
    assert dm.coverage([source], condensed).ok, dm.coverage([source], condensed).render()


def test_endpoint_in_a_condensed_fenced_block_counts():
    source = "POST https://example.signalwire.com/api/a\n"
    assert dm.coverage([source], "```\nPOST /api/a\n```\n").missing["endpoints"] == set()


# Regression review of the parser rewrite

def test_indented_block_inside_mdx_components_is_read():
    page = '<Tabs>\n  <TabItem value="a">\n\n    **`x`** `int` — default: 5\n\n  </TabItem>\n</Tabs>\n'
    assert "x" in dm.extract_identifiers(page)["fields"]
    assert dm.extract_defaults(page) == [("x", "5")]
    source = "**`timeout`** `int` — default: 60\n"
    assert dm.coverage([source], "Parameters:\n\n    - `timeout` int, default 60\n").ok


@pytest.mark.parametrize("gap", ["", "\n"])
def test_value_bullets_after_a_trigger_ending_a_list_item(gap):
    page = f"- `role` (enum, required) — Valid values:\n{gap}- `user`\n- `assistant`\n"
    assert {"user", "assistant"} <= dm.extract_identifiers(page)["values"]


def test_bare_code_line_is_the_parent_of_the_list_under_it():
    source = "**`connect.timeout`** `int` — default: 60\n\n**`parallel.timeout`** `int` — default: 30\n"
    swapped = "`connect` object\n  - `timeout` int, default 30\n\n`parallel[]` list\n  - `timeout` int, default 60\n"
    right = "`connect` object\n  - `timeout` int, default 60\n\n`parallel[]` list\n  - `timeout` int, default 30\n"
    assert len(dm.coverage([source], swapped).bad_defaults) == 2
    assert dm.coverage([source], right).ok, dm.coverage([source], right).render()


def test_rest_field_name_has_no_spaces():
    page = "- `GET /api/relay/rest/queues` (List queues)\n"
    assert dm.extract_identifiers(page)["fields"] == set()


def test_closed_fence_with_a_form_feed_stays_code():
    page = "```\nfoo\x0cbar\n**`fake`** `int`\n```\n"
    assert "fake" not in dm.extract_identifiers(page)["fields"]


def test_bold_code_table_cell_is_not_a_value():
    page = "| Header | Type | Default |\n|---|---|---|\n| **`X-Request-Id`** | `string` | `none` |\n"
    values = dm.extract_identifiers(page)["values"]
    assert "X-Request-Id" not in values and "none" in values


@pytest.mark.parametrize("page", [
    "Valid values:\n\n- `a`\n  The a role.\n- `b`\n",
    "Valid values:\n\n- `a`\n\n  More about a.\n\n- `b`\n",
    "Valid values:\n\n1. `a`\n2. `b`\n",
])
def test_value_list_items_that_run_long_or_are_numbered(page):
    assert {"a", "b"} <= dm.extract_identifiers(page)["values"]


def test_value_run_stops_at_an_outer_list_item():
    page = "- `mode` (string) — Valid values:\n  - `a`\n  - `b`\n- `other` (string) — Other.\n"
    lines = dm.page_lines(page)
    assert lines[0].followed_by == ("a", "b")


# Regression review 2 of the parser rewrite

def test_value_list_ends_at_a_rule():
    page = "Valid values:\n\n- `a`\n- `b`\n\n---\n\n- `c`\n- `d`\n"
    values = dm.extract_identifiers(page)["values"]
    assert {"a", "b"} <= values and not {"c", "d"} & values


def test_prose_starting_with_code_does_not_own_the_next_list():
    source = "**`timeout`** `int` — default: 60\n"
    condensed = "`connect.to` picks the destination; the other properties:\n- `timeout` int, default 60\n- `y` see `timeout` (default 30)\n"
    assert dm.coverage([source], condensed).ok, dm.coverage([source], condensed).render()
    assert dm.page_lines("`calling.call.state` payload:\n- `params.call_id` string\n")[1].path == "params.call_id"


def test_owner_line_before_an_indented_block():
    lines = dm.page_lines("`connect` object\n\n    - `timeout` int, default 60\n")
    assert lines[-1].path == "connect.timeout"


# Regression review 3: nested blocks see their neighbours

@pytest.mark.parametrize("page", ["Intro.\n\n![](x.png)\n\n- `a`\n", "[](https://x)\n", "[![](i.png)](https://x)\n"])
def test_paragraph_with_no_text_does_not_crash(page):
    dm.extract_identifiers(page)


@pytest.mark.parametrize("page", [
    "Valid values:\n\n    - `a`\n    - `b`\n",
    "<Note>\nValid values:\n</Note>\n\n- `a`\n- `b`\n",
    "Valid values:\n<!-- x -->\n\n- `a`\n- `b`\n",
    "> Valid values:\n\n- `a`\n- `b`\n",
    "Valid values:\n\n<Note>\n- `a`\n- `b`\n</Note>\n",
    'Valid values:\n\n<Tabs>\n    <TabItem value="x">\n    - `a`\n    - `b`\n</Tabs>\n',
    "Valid values:\n```\n- `a`\n- `b`\n",
])
def test_value_list_through_any_wrapper(page):
    assert {"a", "b"} <= dm.extract_identifiers(page)["values"]


def test_list_item_opening_with_an_html_tag_keeps_the_list_owner():
    lines = dm.page_lines("- <Tip>\n\n  `connect` object\n\n  - `timeout` integer\n")
    assert [l.path for l in lines if l.path and l.path.endswith("timeout")] == ["connect.timeout"]


@pytest.mark.parametrize("opener", ["<!-- unclosed", "<!DOCTYPE html>", "<?xml version='1.0'?>", "<![CDATA[x]]>"])
def test_html_the_stripper_cannot_shrink_does_not_loop(opener):
    assert "a" in dm.extract_identifiers(f"{opener}\n\nValid values:\n\n- `a`\n")["values"]


# Trial run findings

@pytest.mark.parametrize("default, value", [
    ("`*`", "*"),
    ("*", "*"),
    ("`[]`", "[]"),
    ('`["PCMU", "PCMA"]`', '["PCMU", "PCMA"]'),
    ('["PCMU","PCMA"]', '["PCMU","PCMA"]'),
    ('{"a":1}', '{"a":1}'),
])
def test_default_written_as_code_is_a_literal(default, value):
    assert dm.extract_defaults(f"- `user` (string, optional, default: {default})\n") == [("user", value)]


def test_default_written_as_code_is_checked():
    source = '- `user` (string, optional, default: *)\n- `codecs` (list of string, optional, default: ["PCMU","PCMA"])\n'
    right = '- `user` string, default `*`\n- `codecs` array, default `["PCMU","PCMA"]`\n'
    wrong = '- `user` string, default `x`\n- `codecs` array, default `["OPUS"]`\n'
    assert dm.coverage([source], right).ok, dm.coverage([source], right).render()
    assert {n for n, _ in dm.coverage([source], wrong).bad_defaults} == {"user", "codecs"}


def test_stamp_with_a_bad_date_exits_with_a_message(tmp_path, capsys):
    skill = tmp_path / "SKILL.md"
    skill.write_text("Bundled docs verified against live docs: never\n")
    with pytest.raises(SystemExit) as e:
        dm.main(["stamp", str(skill), "2026-12-2"])
    assert "2026-12-2" in str(e.value.code)
    assert skill.read_text() == "Bundled docs verified against live docs: never\n"


@pytest.mark.parametrize("stated", ['default `["ended"]`', "default [ended]", "default ['ended']", "default ended"])
def test_array_default_may_be_written_without_json_quoting(stated):
    source = '- `status_events` (list of enum, optional, default: ["ended"])\n'
    assert dm.coverage([source], f"- `status_events` list, {stated}\n").ok


def test_empty_array_default_must_be_stated():
    source = "- `tags` (list of string, optional, default: [])\n"
    assert dm.coverage([source], "- `tags` list, default `[]`\n").ok
    assert dm.coverage([source], "- `tags` list, default none\n").bad_defaults


def test_array_default_with_extra_items_fails():
    source = '- `codecs` (list of string, optional, default: ["PCMU","PCMA"])\n'
    assert dm.coverage([source], "- `codecs` list, default [PCMU, PCMA, G722]\n").bad_defaults


def test_spaced_json_array_default_is_read_whole():
    source = '- `codecs` (list of string, optional, default: ["PCMU", "PCMA"])\n'
    assert dm.extract_defaults(source) == [("codecs", '["PCMU", "PCMA"]')]
    assert dm.coverage([source], "- `codecs` list, default [PCMU, OPUS]\n").bad_defaults


def test_quoted_default_in_code_loses_its_quotes():
    assert dm.extract_defaults('- `method` (string, optional, default: `"GET"`)\n') == [("method", "GET")]


def test_multi_word_default_needs_its_spaces():
    source = "**`params.app_name`** `string` — default: swml app\n"
    assert dm.coverage([source], "- `app_name` string, default swmlapp\n").bad_defaults
    assert dm.coverage([source], "- `app_name` string, default swml  app\n").ok


# Review of the symbolic-default commit

CODECS = '- `codecs` (list of string, optional, default: ["PCMU","PCMA"])\n'
ENDED = '- `status_events` (list of enum, optional, default: ["ended"])\n'


def test_array_items_may_each_be_in_backticks():
    assert dm.coverage([CODECS], "- `codecs` list, default [`PCMU`, `PCMA`]\n").ok
    assert dm.coverage([CODECS], "- `codecs` list, default `PCMU`, `PCMA`\n").ok


@pytest.mark.parametrize("stated", ["default `ended`, `answered`", "default 'ended', 'answered'", "default ended, answered"])
def test_an_extra_quoted_array_item_fails(stated):
    assert dm.coverage([ENDED], f"- `status_events` list, {stated}\n").bad_defaults


def test_array_item_followed_by_prose_still_counts():
    assert dm.coverage([ENDED], "- `status_events` list, default ended, which covers every outcome\n").ok


@pytest.mark.parametrize("default", ["`Inherits the top-level timeout, then 60 seconds`", "`Based on SignalWire settings`"])
def test_descriptive_default_in_code_is_not_checked(default):
    assert dm.extract_defaults(f"**`x.timeout`** `int` — default: {default}\n") in ([], [("x.timeout", "none")])


def test_array_of_empty_strings_is_not_checked():
    assert dm.extract_defaults('- `tags` (list of string, optional, default: [""])\n') == []


@pytest.mark.parametrize("default", ['`"a" or "b"`', "`'a', 'b'`"])
def test_unbalanced_quotes_are_not_stripped(default):
    got = dm.extract_defaults(f"- `m` (string, optional, default: {default})\n")
    assert ("m", 'a" or "b') not in got and ("m", "a', 'b") not in got


def test_numeric_array_items_keep_their_spelling():
    source = "- `levels` (list of number, optional, default: [1e3, 2.50])\n"
    assert dm.coverage([source], "- `levels` list, default [1e3, 2.50]\n").ok


@pytest.mark.parametrize("stated", ["default PCMU, PCMA — codecs to offer", "default `PCMU`, `PCMA` — codecs to offer",
                                    "default PCMU, PCMA; see below"])
def test_unbracketed_list_followed_by_a_description(stated):
    assert dm.coverage([CODECS], f"- `codecs` array, {stated}\n").ok


@pytest.mark.parametrize("default", ["`[PCMU, PCMA]`", "`['PCMU', 'PCMA']`", "[PCMU, PCMA]"])
def test_bracketed_list_default_is_read_whole(default):
    source = f"- `codecs` (list of string, optional, default: {default})\n"
    assert dm.coverage([source], "- `codecs` array, default PCMU\n").bad_defaults
    assert dm.coverage([source], "- `codecs` array, default [PCMU, PCMA]\n").ok


def test_nested_array_default_copied_verbatim():
    source = "- `x` (array, optional, default: `[[1,2],[3]]`)\n"
    assert dm.coverage([source], "- `x` array, default [[1,2],[3]]\n").ok
    assert dm.coverage([source], "- `x` array, default [[1,2]]\n").bad_defaults


# Review of the list-default commit

@pytest.mark.parametrize("literal", ["%Y-%m-%d", "{{var}}", "*.wav", "#000000", "50%", "https://a.com/x?y=1",
                                     '{"a": 1}'])
def test_one_token_code_span_default_is_a_literal(literal):
    assert dm.extract_defaults(f"**`x`** `string` — default: `{literal}`\n") == [("x", literal)]


@pytest.mark.parametrize("default, value", [
    ("`60 seconds`", "60"), ("`none, unless set`", "none"), ("`swml app`", "swml app"),
    ("`Not set`", None), ("`See below`", None), ("`Inherited from parent`", None), ("`US English`", None),
    ("`{see below for the full shape}`", None), ("`[see below]`", None),
])
def test_multi_word_code_span_default_follows_the_plain_text_rules(default, value):
    assert dm.extract_defaults(f"**`x`** `string` — default: {default}\n") == ([("x", value)] if value else [])


def test_multi_word_list_items_without_brackets():
    source = '- `names` (list of string, optional, default: ["swml app", "other"])\n'
    assert dm.coverage([source], "- `names` list, default swml app, other\n").ok


def test_list_in_parentheses():
    assert dm.coverage([CODECS], "- `codecs` array, default (PCMU, PCMA)\n").ok
    assert dm.coverage([CODECS], "- `codecs` array, default pcmu, pcma\n").bad_defaults  # case matters


def test_quoted_item_with_a_comma():
    source = '- `x` (list of string, optional, default: ["1,000"])\n'
    assert dm.coverage([source], "- `x` list, default 1,000\n").ok
    assert dm.coverage([source], '- `x` list, default "1,000"\n').ok


@pytest.mark.parametrize("default", ["[see below]", "[the configured value]"])
def test_bracketed_prose_is_not_a_list(default):
    assert dm.extract_defaults(f"**`x`** `string` — default: {default}\n") == []


def test_spaced_empty_list_is_checked():
    source = "- `tags` (list of string, optional, default: [ ])\n"
    assert dm.coverage([source], "- `tags` list, default none\n").bad_defaults
    assert dm.coverage([source], "- `tags` list, default `[]`\n").ok


@pytest.mark.parametrize("stated", ["default [[1, 2], [3]]", "default [[1,2],[3]]"])
def test_nested_lists_compare_by_items(stated):
    source = "- `x` (array, optional, default: `[[1,2],[3]]`)\n"
    assert dm.coverage([source], f"- `x` array, {stated}\n").ok
    source = '- `x` (array, optional, default: [["a"],["b"]])\n'
    assert dm.coverage([source], "- `x` array, default [[a],[b]]\n").ok


# Review of e6c97ce (real-page false passes)

def test_list_of_one_empty_string_is_not_an_empty_list():
    source = "- `ip_auth` (list of string, optional, default: [])\n"
    assert dm.coverage([source], '- `ip_auth` list, default [""]\n').bad_defaults
    assert dm.coverage([source], "- `ip_auth` list, default `[]`\n").ok


def test_list_defaults_are_case_sensitive():
    source = '- `pos_to_expand` (list of string, optional, default: ["NOUN","VERB","ADJ","ADV"])\n'
    assert dm.coverage([source], "- `pos_to_expand` list, default noun, verb, adj, adv\n").bad_defaults
    assert dm.coverage([source], "- `pos_to_expand` list, default NOUN, VERB, ADJ, ADV\n").ok


def test_scalar_defaults_are_case_sensitive_except_literals():
    source = "**`connect.codec`** `string` — default: PCMU\n\n**`connect.ring`** `boolean` — default: true\n"
    assert dm.coverage([source], "- `codec` string, default pcmu\n- `ring` bool, default `True`\n").bad_defaults == [("connect.codec", "PCMU")]


@pytest.mark.parametrize("stated", ["default PCMU/PCMA", "default PCMU, PCMA", "default PCMU:x", "default PCMU|PCMA"])
def test_compound_value_starting_with_the_default_fails(stated):
    source = "**`connect.codec`** `string` — default: PCMU\n"
    assert dm.coverage([source], f"- `codec` string, {stated}\n").bad_defaults


@pytest.mark.parametrize("stated", ["default PCMU, the codec offered first", "default PCMU — codec offered", "default PCMU."])
def test_default_followed_by_prose_passes(stated):
    source = "**`connect.codec`** `string` — default: PCMU\n"
    assert dm.coverage([source], f"- `codec` string, {stated}\n").ok


@pytest.mark.parametrize("default, wrong, right", [
    ("['a, b']", "default a", "default ['a, b']"),
    ("[a, b c]", "default a", "default [a, b c]"),
    ("[US English, UK English]", "default US English", "default [US English, UK English]"),
])
def test_bracketed_default_is_never_cut_to_its_first_word(default, wrong, right):
    source = f"**`x`** `string` — default: {default}\n"
    assert dm.coverage([source], f"- `x` string, {wrong}\n").bad_defaults
    assert dm.coverage([source], f"- `x` string, {right}\n").ok


@pytest.mark.parametrize("stated", ["default PCMU, optional", "(default: PCMU, optional)", "default `PCMU`: first offered",
                                    "default PCMU, required", "default PCMU, deprecated"])
def test_default_followed_by_a_one_word_note_passes(stated):
    source = "**`connect.codec`** `string` — default: PCMU\n"
    assert dm.coverage([source], f"- `codec` string, {stated}\n").ok, stated


@pytest.mark.parametrize("stated", ["default 30, seconds", "(default: 30, seconds)"])
def test_number_followed_by_a_unit_passes(stated):
    assert dm.coverage(["**`x`** `int` — default: 30\n"], f"- `x` int, {stated}\n").ok


@pytest.mark.parametrize("stated", ["default ended, answered", "default 30, 60"])
def test_default_followed_by_a_value_like_word_fails(stated):
    source = "**`x`** `string` — default: ended\n\n**`y`** `int` — default: 30\n"
    condensed = f"- `x` string, {stated if 'ended' in stated else 'default ended'}\n- `y` int, {stated if '30' in stated else 'default 30'}\n"
    assert dm.coverage([source], condensed).bad_defaults


def test_nested_empty_string_is_not_an_empty_list():
    source = "- `x` (array, optional, default: `[[]]`)\n"
    assert dm.coverage([source], '- `x` array, default [[""]]\n').bad_defaults
    assert dm.coverage([source], "- `x` array, default [[]]\n").ok


def test_none_matches_without_case():
    assert dm.coverage(["**`x`** `string` — default: None\n"], "- `x` string, default none\n").ok


# Review of 1043738: a stated default must end where the value ends

CODEC_PAGE = ("**`connect.codec`** `string` — default: PCMU\n\nSupported values: `PCMU`, `PCMA`, `G722`, `L16`.\n\n"
              "**`connect.page_size`** `integer` — default: 50\n")
LIST_PAGE = ('- `codecs` (list of string, optional, default: ["PCMU","PCMA"]) — Codecs. '
             "Supported values: `PCMU`, `PCMA`, `G722`.\n")


@pytest.mark.parametrize("stated", [
    "default PCMU, PCMA (offered in that order)", "default PCMU, PCMA and G722", "default PCMU.wideband",
    "default PCMU#2", "default PCMU, pcma", "default PCMU G722",
])
def test_codec_default_with_more_after_it_fails(stated):
    assert ("connect.codec", "PCMU") in dm.coverage([CODEC_PAGE], f"- `codec` string, {stated}\n- `page_size` int, default 50\n").bad_defaults


@pytest.mark.parametrize("stated", ["default 50, 100 (max)", "default 50, 100."])
def test_number_default_followed_by_another_number_fails(stated):
    assert ("connect.page_size", "50") in dm.coverage([CODEC_PAGE], f"- `codec` string, default PCMU\n- `page_size` int, {stated}\n").bad_defaults


@pytest.mark.parametrize("stated", [
    "default PCMU, the codec offered first", "default PCMU — offered first", "default PCMU, optional",
    "default PCMU (offered first)", "default PCMU.", "defaults to PCMU when the far end allows it",
])
def test_codec_default_followed_by_prose_passes(stated):
    assert dm.coverage([CODEC_PAGE], f"- `codec` string, {stated}\n- `page_size` int, defaults to 50, max 1000\n").bad_defaults == []


def test_list_default_with_an_extra_item_and_prose_fails():
    assert dm.coverage([LIST_PAGE], "- `codecs` array, default PCMU, PCMA, G722 when negotiated\n").bad_defaults
    assert dm.coverage([LIST_PAGE], '- `codecs` array, defaults to `["PCMU","PCMA"]`, so others arrive only when listed\n').bad_defaults == []


def test_star_default_glued_to_more_fails():
    source = "- `user` (string, optional, default: *)\n"
    assert dm.coverage([source], "- `user` string, default *.example\n").bad_defaults
    assert dm.coverage([source], "- `user` string, defaults to `*`, and the REST API defaults the domain\n").ok


def test_backticked_list_of_empty_strings_is_not_checked():
    assert dm.extract_defaults('**`x`** `array` — default: `[""]`\n') == []


@pytest.mark.parametrize("stated", ["default PCMU, PCMA", "default PCMU, PCMA (in order)"])
def test_second_item_fails_even_when_the_page_lists_no_values(stated):
    source = "**`connect.codec`** `string` — default: PCMU\n"
    assert dm.coverage([source], f"- `codec` string, {stated}\n").bad_defaults
    source = "**`x`** `string` — default: ended\n"
    assert dm.coverage([source], "- `x` string, default ended, answered\n").bad_defaults
    assert not dm.coverage([source], "- `x` string, default ended, which covers every outcome\n").bad_defaults


@pytest.mark.parametrize("stated", ["default PCMU—offered first", "default `PCMU`—offered first", "default PCMU…",
                                    "default PCMU?", "default PCMU–offered first"])
def test_default_followed_by_unspaced_punctuation_passes(stated):
    source = "**`connect.codec`** `string` — default: PCMU\n"
    assert not dm.coverage([source], f"- `codec` string, {stated}\n").bad_defaults


def test_list_default_followed_by_an_unspaced_dash_passes():
    assert not dm.coverage([CODECS], '- `codecs` array, defaults to `["PCMU","PCMA"]`—in order\n').bad_defaults


# Review of 6840c8e: a second value reached through a joining word or range

JOIN_PAGE = ("**`connect.codec`** `string` — default: PCMU\n\nSupported values: `PCMU`, `PCMA`.\n\n"
             "**`connect.timeout`** `integer` — default: 60\n\n"
             "**`connect.turn`** `string` — default: both\n\nPossible values: `both`, `inbound`.\n")


@pytest.mark.parametrize("name, stated", [
    ("connect.codec", "default PCMU and PCMA"), ("connect.codec", "default `PCMU` and `PCMA`"),
    ("connect.codec", "default PCMU ... PCMA"), ("connect.turn", "default both or inbound"),
    ("connect.timeout", "default 60 or 120"), ("connect.timeout", "default 60 to 120"),
    ("connect.timeout", "default 60–120"), ("connect.timeout", "default 60—120"), ("connect.timeout", "default 60…120"),
])
def test_second_value_after_a_joining_word_or_range_fails(name, stated):
    leaf = name.split(".")[-1]
    lines = {"codec": "default PCMU", "timeout": "default 60", "turn": "default both"}
    lines[leaf] = stated
    condensed = "".join(f"- `{k}` x, {v}\n" for k, v in lines.items())
    assert [n for n, _ in dm.coverage([JOIN_PAGE], condensed).bad_defaults] == [name]


@pytest.mark.parametrize("stated", ["default false only", "default true always", "default false—read-only"])
def test_bool_default_followed_by_a_one_word_note_passes(stated):
    assert not dm.coverage(["**`x`** `boolean` — default: false\n\n**`y`** `boolean` — default: true\n"],
                           f"- `x` bool, {stated.replace('true', 'false')}\n- `y` bool, default true\n").bad_defaults


@pytest.mark.parametrize("stated", ["default markdown only", "default ended—optional"])
def test_lowercase_default_followed_by_a_one_word_note_passes(stated):
    value = stated.split()[1].split("—")[0]
    assert not dm.coverage([f"**`x`** `string` — default: {value}\n"], f"- `x` string, {stated}\n").bad_defaults


def test_listed_value_inside_prose_after_another_default_passes():
    source = "**`x`** `integer` — default: 0\n\n**`turn`** `string` — default: both\n\nPossible values: `both`, `inbound`.\n"
    assert not dm.coverage([source], "- `x` int, default 0 both ways\n- `turn` string, default both\n").bad_defaults


@pytest.mark.parametrize("stated", ["default 30 — 0 disables the timeout", "default 30 - 0 disables"])
def test_description_starting_with_a_number_passes(stated):
    assert not dm.coverage(["**`x`** `integer` — default: 30\n"], f"- `x` int, {stated}\n").bad_defaults


def test_both_booleans_stated_fails():
    assert dm.coverage(["**`x`** `boolean` — default: false\n"], "- `x` bool, default false, true\n").bad_defaults


@pytest.mark.parametrize("value, stated", [("en-US", "default en-US, en-GB"), ("Polly.Joanna", "default Polly.Joanna, Polly.Matthew")])
def test_mixed_case_default_followed_by_another_fails(value, stated):
    assert dm.coverage([f"**`x`** `string` — default: {value}\n"], f"- `x` string, {stated}\n").bad_defaults


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
