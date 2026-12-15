# Keeping the skill current with SignalWire's docs

These instructions are for the agent that keeps the skill in step with the live SignalWire docs. The docs reach the skill in two ways, and both matter:

- **Reference pages are condensed** into `skills/signalwire/docs/`. These are the SWML reference, the REST API reference, the Call Flow Builder reference, and catalogs of exact identifiers such as the TTS voice lists, listed in `pages.txt`.
- **Everything else is written by hand** into the skill's own files: guides, platform pages, compliance and carrier rules, and best-practice pages, listed in `watch.txt`. These pages aren't condensed, but they hold facts, limits, and procedures a developer needs, so a change to one is a change the skill has to pick up. See [Docs outside the reference](#docs-outside-the-reference).

The mechanical steps (fetching, hashing, the coverage check, the freshness date) are in `docs_mirror.py`, in the same directory as this file. Run every command below from the repository root. The paths assume it, and the raw-page cache is only ignored by git at `tools/docs_mirror/cache/`.

Each condensed file lives at the path of its live URL under `skills/signalwire/docs/`: `https://signalwire.com/docs/swml/reference/calling/connect.md` becomes `skills/signalwire/docs/swml/reference/calling/connect.md`. REST resources are the exception (see below).

## The reader

The reader is Claude, partway through writing SWML, a REST call, or a webhook handler. It reads a condensed page when the SignalWire MCP server isn't connected, or when it wants an exact fact for fewer tokens than the live page costs. It already knows telephony, HTTP, YAML, and JSON. It needs the one fact it is missing, stated exactly, and it needs to trust that a fact missing from the page is missing from SignalWire.

## Keep

- Every parameter, field, and property, with its type, whether it is required, its default, and its allowed values.
- Every constraint and scoping rule: "rejected without the leading `+`", "SIP targets only", "ignored when `to` starts with `queue:`", "case-sensitive", value ranges, length limits, reserved names.
- Every endpoint: method and path.
- Response fields and status codes, plus any error that is specific to this page.
- Behavior a developer would otherwise get wrong: ordering, what runs when, what happens on failure, what is advisory or best-effort.
- Anything stated as a warning, note, or caution in the source. A recommendation the source makes ("choose a small, fast model") counts as a fact. Keep it and attribute it to the source; don't add your own.

## Drop

- The page preamble (`> This page is for…`, `> Fetch clean Markdown…`).
- Introductory sentences that restate the title or the parameter name.
- The JSON copy of an example that also appears in YAML. Keep the YAML.
- The full Basic Auth explanation on REST pages. State the required API token scope in one line.
- Generic error responses (`422` validation list, `500`) after the first time they appear in a file.
- "Learn more" links whose target adds no fact needed here. Keep a link when it carries a fact, such as "form-encoded requests go to the Compatibility API".
- Request and response JSON examples and SDK code on REST pages, when the schema already shows the same shape.
- Repeated copies of one example in several SDK languages. Keep one language in full (Python), and for each other language give one line with its package, its version when the page gives one, any method names that differ, and any setup arguments that differ (`contexts=["default"]`, `host`).
- Schema type names that only label a group of fields (`WebhooksCallingInboundCallWebhookPayloadVars`). Keep a type name another field refers to.
- "Replace these values" tables of placeholders (`<YOUR_SPACE>`, `<YOUR_API_TOKEN>`), except for what they say that's a fact, such as the token scope or the form of a URL.
- Transitional and marketing prose.

## Never

- Add a fact, default, or example that is not in the source. If the source is ambiguous, keep its wording rather than resolving it.
- Merge two parameters that look alike into one description, or generalize a rule that the source scopes to one case. Listing several names on one line, as the format rules below allow, isn't merging: each name keeps everything the source says about it.
- Give advice or opinions. The skill's hand-written files in `skills/signalwire/workflows/` hold those; this layer holds facts.
- Fix something that looks like a mistake in the source, such as an example with broken YAML or a field the page names but never defines. Keep it as written, mark it "(as in source)", and list it in your run report so the docs team can fix the live page.

## Format

Start every file with its source, as a full URL ending in `.md`, so Claude can fetch the live page without building a URL:

```
# connect (SWML method)
Source: https://signalwire.com/docs/swml/reference/calling/connect.md
```

A file condensed from several pages lists each one, and each endpoint block repeats its own source URL.

Write one line per parameter, with its name in backticks and its type, required or default, and allowed values on that same line. The coverage check only counts a parameter or an allowed value as present when it is inside inline backticks (not a fenced example), and checks a default where the file states it (see below).

Write a default in one form: `default X`, `(default: X)` or `defaults to X`. X is the whole value as the source gives it, except that a number given with a unit is written as just the number. It ends at the first semicolon; comma, period or colon followed by a space or at the end of the line; dash with a space on each side; opening parenthesis after a space; closing parenthesis; or the end of the line. A value in backticks, a bracketed list or a JSON object is read whole, so put a value that contains any of those characters in backticks (`` default `now()` ``); one of those end markers must still follow it (`` default `60` (seconds) ``, not `` default `60` seconds ``). Anything after that is description: `default 60 — seconds to wait`, `default 60 (seconds)`, `default false, true enables it`. So units and second values never go inside X: write `default 60 (seconds)`, not `default 60 seconds`, and never `default PCMU | PCMA` or `default 60–120`. Write a list default as a bracketed list with the source's items in order (`default [PCMU, PCMA]`; quotes and backticks around items are optional), and an empty one as `[]`. A `*` or a JSON object is written the same way as any other value. The check compares X with the source's value: case matters, except in `true`, `false`, `null` and `none`. Every place that states a property's default must state it right:

- Each line that starts with the property's name and gives a value. The name is the property's path written out (`parallel[].timeout`), or a shorter name completed by the list items the line is indented under. A bare name means the nearest property with that name; when there's a choice, the one under the root most of the page's properties share (on the `connect` page, a top-level `timeout` line is `connect.timeout`).
- A default written right after a mention of the property, or in parentheses later in the same clause before any other code: `` `timeout` (default 60) `` in a summary of shared properties, or ``only events in `call_state_events` are sent (default ['ended'])``.

A property whose own lines give no value fails, even when another line states it. A stated default that describes rather than gives a value (three or more words, starting lowercase, with no number: ``inherits top-level `timeout` ``) isn't compared. When the sources give one name different defaults on different pages (a `page_size` of 50 on one endpoint and 25 on another), each line may state either, each value must appear, and no line may state another value.

A default that the source gives on its own line (`**Default:** …`) goes on the parameter's line. A default shown only in a fenced example doesn't count.

```
- `timeout` int, default 60 — seconds to wait for an answer
- `encryption` string, default optional — values: `mandatory` | `optional` | `forbidden`
- `to` string, required — E.164 with leading `+` (without it: rejected), `sip:`/`sips:` URI, Resource Address path, `queue:<name>`, `call:<call_id>`, or `stream:wss://…` (`ws://` rejected). `queue:`/`call:`/`stream:` must be lowercase.
```

These lines are from `connect`. Copy their format, not their values: a parameter with the same name can allow different values on another page. On REST domain applications, for example, `encryption` allows `required` where `connect` allows `mandatory`.

Write nested properties as dotted or `[]` paths (`headers[].name`), or indent them under their parent. Use the same name as the source.

Several fields may share a line when they have the same type, the same required or optional status, the same rule for when they are present, and no default, as with a group of SIP `*_host`, `*_uri` and `*_user` fields. Put each name in its own backticks. Several fields may also share one description written once after the list. Fields whose descriptions differ only in which part of the same thing they hold (`*_host`, `*_uri`, `*_user`) may share one description that names each part in the same order as the fields.

A table that lists parameters without describing them (a table of timing parameters and their ranges) keeps its rows as the source gives them.

When a page repeats the same properties under several tabs or modes (single, parallel, serial), list them once, say which modes they apply to, and then spell out every difference for each mode. Merge only text that is identical in the source.

Keep examples only when they show something the parameter list does not, such as nesting, the shape of a payload, or how two parameters combine. Keep one example per distinct mode, cut to the lines that matter. Long strings inside a kept example may be shortened (`"Hello..."`).

Rewrite every SignalWire docs link as a full URL ending in `.md` (`https://signalwire.com/docs/swml/reference/calling/enter-queue.md`). Do not leave relative or root-relative links (`/docs/...`, `#anchor`); Claude may refuse to follow those. A link to a section becomes the page URL followed by the section's name in text: `https://signalwire.com/docs/swml/reference/calling.md (section "Document-fetching webhook")`. Leave links outside the SignalWire docs as they are.

Write the REST base URL as `https://{Your_Space_Name}.signalwire.com`. The sources percent-encode the braces.

## REST endpoints: one file per resource

Condense every endpoint of one resource (create, get, list, update, delete) into a single file, for example `docs/apis/rest/queues.md`:

1. The resource object schema, once.
2. One block per endpoint: method and path (`GET /api/relay/rest/queues`, or with the base URL in front of the path), source URL, API token scope, path parameters, request parameters, and the response, written as "returns the queue object" when it matches the schema. Spell out only the ways an endpoint differs from the others, such as paging fields on list or which fields update accepts. Repeat the path parameters in every block, since each endpoint is read on its own.
   - An endpoint that returns some other object (assigning a domain application returns a Fabric address) gives that object's schema in its own block.
   - A response that is one of several types gives the fields they share once, then what differs for each type, such as the value of `type`.
3. Errors and status codes, once, noting any endpoint that differs. List the codes each endpoint's page gives; don't add a code the page leaves out, and don't state that one is missing (that goes in your run report).

A rule that several endpoints give word for word, such as the length limits on a SIP domain on create and on update, is written once in the first endpoint's block, and the others point to it.

## Webhook payload pages

Treat these as a payload schema. Give when the webhook is sent and what triggers it, the top-level fields, then the nested fields as dotted paths, then the delivery notes (for example, that delivery is best effort). There is no endpoint or scope line: a bare method at the top of the page (`POST` with no path) becomes a sentence, "SignalWire sends this payload as a POST".

A raw JSON example of the payload follows the rule for examples under Format: drop it when the field list shows the same shape.

## Catalog pages

Treat a catalog, such as a TTS engine's voice list, as data. Keep every entry with its exact identifier (the voice string, model, or language code) and the attributes the source gives for it, one entry per line or as a table. Keep how an identifier is written in a voice string, such as `elevenlabs.mark:eleven_turbo_v2_5`. Drop audio samples and descriptions of how a voice sounds unless they're the only way the source tells voices apart. Attributes the source uses to choose a voice, such as language or gender, stay.

A catalog table inside another kind of page, such as the ringtone list on `play`, follows the same rule: every entry, with its identifier in backticks.

The usage section of a catalog page shows where an identifier goes. Keep one example for each place it goes (SWML, Relay, REST, the Dashboard), cut to the lines that show it. SDK samples that differ only in where the identifier goes become one line per language naming the method and argument.

## Verify before writing

1. Run `tools/docs_mirror/docs_mirror.py coverage --condensed <file> <source.md>...`. It fails when the file is missing a field, an allowed value, an endpoint, a status code, or a literal default named in the source: a word, number or short phrase, `*`, or a JSON array or object. Fix every failure by restoring the fact, not by working around the check. A line starting `unchecked:` means the check found nothing it recognizes in that source, so it verified nothing; check that source entirely by hand in step 2.
2. Then read the source again from top to bottom. The coverage check sees names, values, endpoints, status codes, and short literal defaults. Check these by hand, because it cannot:
   - Every constraint, warning, and behavior sentence, such as "a number without `+` is rejected".
   - Descriptive defaults ("Based on SignalWire settings", "Inherits the top-level timeout, then 60 seconds"), whether or not the source puts them in code, and defaults that appear only in prose ("by default, only `ended`").
   - That each allowed value is listed under the right field. The check only confirms a value appears somewhere in the file.
   - Differences between modes or object paths that share a parameter name.

   On a catalog page the check confirms little beyond the identifiers, so this re-read is the verification.
3. Record the token counts before and after (`tools/docs_mirror/docs_mirror.py tokens <file>...`).

## Updating a changed page

When a page that already has a condensed file changes, update that file in three steps.

1. **Fold in the new text.** Read the new source against the condensed file and find every fact that was added, changed, or removed. Put new and changed text into the condensed file next to the parameter or section it belongs to, in the source's own words for now, and take out what the source no longer says. Leave lines whose facts didn't change as they are.
2. **Condense.** Condense the result with the rules above, so the folded-in text reads like the rest of the file.
3. **Evaluate.** Check that the re-condensed file is correct:
   - Run the coverage check and read the source again from top to bottom, as in [Verify before writing](#verify-before-writing).
   - Compare the file with its previous version (`git diff`). Everything it no longer says must be gone from the source, and every changed fact must match the source.
   - In your run report, list each fact whose meaning reversed or changed in a way a reader of the old copy would get wrong, such as a duration unit that now means minutes instead of seconds.

## Docs outside the reference

Pages outside the reference (guides, platform pages, compliance rules) aren't condensed, but they're still where many of the facts a developer needs live: limits, procedures, carrier and compliance rules, and the right way to combine features. When a page in `watch.txt` changes, or a new one appears, decide what the change means for someone building on SignalWire, and write that into the skill by hand.

**Where it goes.** Put it in the workflow file that covers the topic; the "Which Workflow to Read" table in `skills/signalwire/SKILL.md` maps topics to files. A new topic that no workflow covers gets a new file in `skills/signalwire/workflows/` and a row in that table.

**What to write.** Write only what is specific to SignalWire: a parameter, limit, behavior, error string, or Dashboard feature. Leave out general telecom and development practice the reader already knows, such as audio formats, "test with real calls", or using environment variables.

- A platform behavior, limit, or trap goes in the file's `## Gotchas` section, near the end.
- A procedure that spans several pages (for example, reserving numbers before a campaign is approved) goes in the body as a short workflow.
- Don't restate a fact that's on a reference page. Link to its condensed file (`../docs/swml/reference/calling/connect.md` from a workflow) or name its live URL in full.
- Keep a fact the docs don't have yet, and drop it once the docs cover it.

**How to write it.** The skill has opinions that these updates must keep:

- Code governs and the prompt guides. Anything that must happen every time, such as identity checks, prices, or whether a transfer or charge runs, belongs in code, not the prompt.
- Prompt examples say what the agent should do, not what it must never do. Anything that must never happen is enforced in code.
- The skill triggers on any telephony, messaging, video, or voice AI build where no provider is named. Don't narrow the `description` to builds that mention SignalWire.

Links inside the skill are relative to the file that contains them. Commands in `commands/` name workflow files as files in the signalwire skill (`workflows/<file>.md`), never as repository paths, and use no host-specific variables, because the skill also runs outside Claude Code.

## The routine

Each page belongs to one of two lists in this directory. Both use the same format: one URL per line, with lines starting with `#` treated as comments. `# skip: <url> — <reason>` records a page left out on purpose, and `# review:` marks a judgment call worth a second look.

- `pages.txt`: reference pages to condense. A page is reference when its URL is under `/reference/` or `/apis/`, or when it's a catalog of exact identifiers, such as the TTS voice lists.
- `watch.txt`: other pages that hold facts, procedures, or limits. These feed hand-written updates.

Skip overviews, conceptual explainers, onboarding, and the changelog. The Compatibility API (LaML/cXML) is out of scope, and so are the Browser SDK and Server SDK docs, which belong to separate SDK skills.

Two more files hold the state between runs:

- `manifest.json` records the hash of each page as last processed, for both lists. Commit it. The first `check` runs without it and reports every page as new. Read and update the copy on the `docs-mirror` branch while its pull request is open (see [The pull request](#the-pull-request)), so pages already handled there aren't reported again.
- `cache/` holds the raw pages from the latest fetch. It is ignored by git; delete it whenever you like.

- **Daily:** start on the `docs-mirror` branch, as described in [The pull request](#the-pull-request). Then run `tools/docs_mirror/docs_mirror.py check --manifest tools/docs_mirror/manifest.json --urls-file tools/docs_mirror/pages.txt --urls-file tools/docs_mirror/watch.txt`. Pass both lists. A recorded page is reported as removed when it is gone, or when it is in neither `pages.txt` nor `watch.txt`.
  - For each changed or new page in `pages.txt`, run `tools/docs_mirror/docs_mirror.py fetch --out tools/docs_mirror/cache <url>`, and condense it from the copy in `tools/docs_mirror/cache/`. A new page is condensed and verified as above; a page that already has a condensed file is updated as described in [Updating a changed page](#updating-a-changed-page).
  - For each changed or new page in `watch.txt`, fetch it the same way and update the hand-written files as described in [Docs outside the reference](#docs-outside-the-reference).
  - Once a page is handled (it passes verification, or its hand-written update is done), mark it processed with `tools/docs_mirror/docs_mirror.py record --cache tools/docs_mirror/cache --manifest tools/docs_mirror/manifest.json <url>`. This stores the hash of the copy you worked from. Don't record a page you couldn't finish; the next run reports it again.
  - Pages under `errors` failed to load (a timeout or a 5xx, after one retry). They are not removed; the next run checks them again. Mention them in your run report if they fail two runs in a row.
  - Pages under `gone` return 404 or 410 and were never processed, so the URL is likely wrong or the page moved. Find its current URL in the product index and fix the list, or remove it.
  - Compare the product indexes (the `llms.txt` files) with both lists to find new pages, and add each one to the list it belongs in.
  - Pages under `moved` redirect to the URL shown. Replace the old URL in its list with the new one; the next run reports the new URL as new.
  - When a page is removed or moved, flag it for review instead of keeping the old copy.
  - `fetch` writes every page it can and names the rest (gone, moved, or failed) on stderr, exiting 1 when any page wasn't fetched.
- **First run:** `skills/signalwire/SKILL.md` doesn't mention `docs/` yet; it only carries the date as a hidden comment. In the same pull request that first fills `docs/` with every page in `pages.txt`, replace that comment with a section like this one and stamp it, so Claude knows the copy exists and when to trust it. Also update any SKILL.md sentence that still calls it "the bundled reference" so it names `docs/`.

  ```markdown
  ## Bundled Docs

  Bundled docs verified against live docs: never

  `docs/` holds condensed copies of the SignalWire reference pages, each at the path of its live URL: `https://signalwire.com/docs/swml/reference/calling/connect.md` is `docs/swml/reference/calling/connect.md`. A REST resource is one file, such as `docs/apis/rest/queues.md`. Each file starts with the URL of its live page.

  For an exact parameter name, default, allowed value, endpoint, or payload field, use the first of these you can: the SignalWire MCP server, the live page fetched with `curl -sL <url>.md`, or the copy in `docs/`. If the date above is more than two weeks old, confirm what you take from `docs/` against the live page when you can, or tell the user which details to check.
  ```

- **Stamping the date:** SKILL.md carries the line `Bundled docs verified against live docs: YYYY-MM-DD` (`never` until the first run). It means "last confirmed against the live docs", not "last changed". Run `tools/docs_mirror/docs_mirror.py stamp skills/signalwire/SKILL.md <today>` on a run that passes every check and commits changes, and at least once a week otherwise. Every change to SKILL.md produces a plugin release, so don't stamp a run that changes nothing else unless the date is a week old.
- **When a skipped page changes substantially:** check it against the scope rule again, because it may now hold facts.
- **Quarterly:** check every page in the product indexes against the scope rule to catch restructuring.

## The pull request

Every run's changes go in one pull request, from a branch named `docs-mirror`. Every run commits `manifest.json`, so separate pull requests would conflict on it, and a page handled in an unmerged pull request would be reported again the next day.

- **If a `docs-mirror` pull request is open,** check out its branch and merge `main` into it before running `check`. Add the run's commits to it and push. Add the run's report to the pull request description under a heading with the date.
- **If none is open,** create `docs-mirror` from `main` (delete an old branch of that name first), run the routine, push, and open the pull request.
- Ask for it to be merged every few days, so it stays reviewable. After it merges, the next run starts a new one from `main`.
- Don't change `version` in `.claude-plugin/`. A check fails any pull request that does; the release workflow sets it after merge (see `RELEASING.md`).
- The repository is public. Keep internal names, tools, people, and processes out of commit messages, pull request descriptions, and committed files.
- List any likely mistakes you found in the live docs, so they can be fixed at the source.
