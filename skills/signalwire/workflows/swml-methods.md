# SWML Method Reference

SWML (SignalWire Markup Language) is a YAML/JSON document format for scripting calls and messages. A document declares `version: 1.0.0` and a `sections` map whose `main` section runs first; each section is an array of method statements executed in order. SWML comes in two flavors: **Calling** documents (voice calls — the full method set below) and **Messaging** documents (inbound SMS, MMS, and RCS handling — a smaller method set, see [Messaging SWML](#messaging-swml)). This file is a reference for the methods not covered in depth by other workflow docs; the index links each method to where it's documented.

## Method Index (Calling)

| Method | Purpose | Documented in |
|--------|---------|---------------|
| `ai` | Conversational AI agent that speaks with the caller | [voice-ai.md](voice-ai.md) |
| `ai_sidecar` | Real-time AI observer that coaches a human agent via callbacks | [ai-sidecar.md](ai-sidecar.md) |
| `amazon_bedrock` | Amazon Bedrock voice agent interaction | [below](#amazon-bedrock) |
| `answer` | Answer an inbound call | [call-control.md](call-control.md), [inbound-call-handling.md](inbound-call-handling.md) |
| `cond` | Branch on JavaScript conditions | [below](#cond) |
| `connect` | Dial a destination (phone/SIP/queue/call/stream) and bridge it to the call | [below](#connect), [call-control.md](call-control.md) |
| `denoise` | Start noise reduction | [below](#denoise--stop_denoise) |
| `detect_machine` | Answering machine (AMD) + fax detection | [below](#detect_machine) |
| `enter_queue` | Place the call in a named queue | [below](#enter_queue) |
| `execute` | Call a section or URL as a subroutine | [inbound-call-handling.md](inbound-call-handling.md) |
| `execute_rpc` | Send a call command to another call, or start an outbound call | [below](#execute_rpc) |
| `goto` | Jump to a label in the current section | [below](#goto--label) |
| `hangup` | End the call | [call-control.md](call-control.md) |
| `join_conference` | Join an ad-hoc audio conference | [below](#join_conference) |
| `join_room` | Join a RELAY video room by name, not by address | [below](#join_room) |
| `label` | Mark a jump target for `goto` | [below](#goto--label) |
| `live_transcribe` | Real-time transcription to a webhook | [below](#live_transcribe) |
| `live_translate` | Real-time translation with TTS playback | [below](#live_translate) |
| `pay` | Secure payment collection via DTMF | [below](#pay) |
| `play` | Play audio, TTS, silence, or ringtone | [call-control.md](call-control.md) |
| `prompt` | Play audio and collect digits/speech | [call-control.md](call-control.md), [inbound-call-handling.md](inbound-call-handling.md) |
| `receive_fax` | Receive a fax on this call | [below](#receive_fax) |
| `record` | Foreground recording (blocks until done) | [call-control.md](call-control.md) |
| `record_call` | Background call recording | [inbound-call-handling.md](inbound-call-handling.md), [call-control.md](call-control.md) |
| `request` | Send an HTTP request, optionally save the response as variables | [below](#request) |
| `return` | Return from `execute` or exit the script | [below](#return) |
| `send_digits` | Send DTMF tones | [below](#send_digits) |
| `send_fax` | Send a PDF as a fax | [below](#send_fax) |
| `send_sms` | Send an SMS from the call | [outbound-calling.md](outbound-calling.md) |
| `set` | Set script variables | [inbound-call-handling.md](inbound-call-handling.md), [call-control.md](call-control.md) |
| `sip_refer` | Send a SIP REFER to a SIP call | [below](#sip_refer) |
| `sleep` | Pause execution | [outbound-calling.md](outbound-calling.md) |
| `stop_denoise` | Stop noise reduction | [below](#denoise--stop_denoise) |
| `stop_record_call` | Stop a background recording | [below](#stop_record_call) |
| `stop_stream` | Stop a WebSocket audio stream | [below](#stream--stop_stream) |
| `stop_tap` | Stop a media tap | [below](#tap--stop_tap) |
| `stream` | Stream call audio to a WebSocket endpoint | [below](#stream--stop_stream) |
| `switch` | Branch on a variable's value | [inbound-call-handling.md](inbound-call-handling.md) |
| `tap` | Tap call media to a WebSocket or RTP destination | [below](#tap--stop_tap) |
| `transcribe` | Whole-call background transcription, delivered at call end | [below](#transcribe--transcribe_stop) |
| `transcribe_stop` | Stop a background transcription early | [below](#transcribe--transcribe_stop) |
| `transfer` | Transfer execution to a section, URL, or relay context | [call-control.md](call-control.md) |
| `unset` | Unset variables | [below](#unset) |
| `user_event` | Send a custom event to the connected client | [below](#user_event) |

Docs URL pattern: `https://signalwire.com/docs/swml/reference/calling/<method-slug>` (slug uses hyphens, e.g. `detect-machine`).

## Call Analysis

### detect_machine

Detect whether the far end is a `machine` (fax, voicemail) or a `human`, combining AMD and fax detection. Events go to `status_url` as POSTs (`event_type: calling.call.detect`); the current/final result also lands in `${detect_result}`.

Docs: https://signalwire.com/docs/swml/reference/calling/detect-machine

| Property | Type / Default | Description |
|----------|----------------|-------------|
| `detect_message_end` | boolean, `false` | If `true`, stop detection on beep / end of voicemail greeting |
| `detectors` | string, `amd,fax` | Comma-separated detectors to enable (`amd`, `fax`) |
| `end_silence_timeout` | number, `1.0` | Seconds to wait for voice activity to finish |
| `initial_timeout` | number, `4.5` | Seconds to wait for initial voice activity before giving up |
| `machine_ready_timeout` | number, = `end_silence_timeout` | Seconds of finished voice before firing the READY event |
| `machine_voice_threshold` | number, `1.25` | Seconds of ongoing voice required to classify as MACHINE |
| `machine_words_threshold` | integer, `6` | Min words in one utterance to classify as MACHINE |
| `status_url` | string | HTTP(S) URL for detector events |
| `timeout` | number, `30.0` | Max seconds to run the detector |
| `tone` | `CED` (default) or `CNG` | Fax tone to detect (remote side only) |
| `wait` | boolean, `true` | If `false`, run async (`status_url` required); if `true`, block until detection completes |

**Variables set:** `detect_result` (`machine` \| `human` \| `fax` \| `unknown` \| `detecting` \| `error` — lifecycle events `READY`/`NOT_READY`/`finished` appear only in callbacks, never in this variable), `detect_machine_beep` (`true` if a beep was detected), `detect_ms` (detection time in ms).

```yaml
version: 1.0.0
sections:
  main:
    - detect_machine:
        detectors: "amd,fax"
        wait: true
    - cond:
        - when: detect_result == 'machine'
          then:
            - play: { url: "say: Voicemail detected, goodbye." }
            - hangup: {}
        - else:
            - play: { url: "say: Result was ${detect_result}" }
```

## Queuing

### enter_queue

Place the call in a named queue (auto-created if missing). Callers hear hold music while waiting; an agent connects to the queue with `connect`, bridging caller and agent. After the bridge ends, execution continues with the SWML in `execute_after_queue`, or the call hangs up if that property is omitted. If the call leaves without being bridged (`wait_time` expires or the caller hangs up), `execute_after_queue` is not used and the script continues; check `queue_result`.

Docs: https://signalwire.com/docs/swml/reference/calling/enter-queue

| Property | Type / Default | Description |
|----------|----------------|-------------|
| `queue_name` | string, required | Queue to enter; auto-created if it doesn't exist |
| `execute_after_queue` | string, optional | SWML to run after the bridge ends — a URL returning SWML, or an inline SWML document (JSON string). Omitted = hang up when the bridge ends. Not used when the call leaves unbridged |
| `status_url` | string | HTTP(S) URL for queue status events (`calling.call.queue` with `status`: `enqueue`, `leave`, `dequeue`) |
| `wait_url` | string | URL of hold media (WAV, MP3, AIFF, GSM, μ-law), fetched via GET. Default hold music if unset |
| `wait_time` | integer, `180` | Max seconds to wait in the queue before timeout |
| `whisper_url` | string | SWML to run on the queued call when another call connects, before the two calls are bridged — a URL (fetched with POST) or an inline SWML document (JSON string) |

**Variables set:** `queue_result` (`connected` \| `timeout` \| `hangup` \| `failed` \| `empty`), `wait_time` (seconds waited, as a string, `-1` if unavailable), `entry_position`, `entry_size` (position/queue size on entry, as strings, `-1` if unavailable). `wait_time`, `entry_position`, and `entry_size` are set only when the queue operation returns results; when `queue_result` is `failed` they may be unset or left over from an earlier `enter_queue`.

```yaml
version: 1.0.0
sections:
  main:
    - enter_queue:
        queue_name: "sales_queue"
        status_url: "https://example.com/queue-status"
        wait_time: 1800
        whisper_url: "https://example.com/whisper-swml"
        execute_after_queue: "https://example.com/post-call-swml"
    - cond:
        # `hangup` means the caller is already gone, so don't play on it
        - when: "queue_result == 'timeout' || queue_result == 'failed'"
          then:
            - play: { url: "say: We could not connect you." }
```

### connect

Dial one destination, or several with `parallel`, `serial`, or `serial_parallel`, and bridge the answered one. A single `to` may be an E.164 number (the leading `+` is required; `15552345678` is rejected), a SIP URI, a Resource Address, `queue:<name>`, `call:<id>` (a call in progress in the same project), or `stream:wss://`. An unencrypted `stream:ws://` URL is rejected. `queue:`, `call:`, and `stream:` must be lowercase.

`parallel`, `serial`, and `serial_parallel` dial at most **20 destinations in total** (a deployment default; `serial_parallel` counts across groups). Any destination after the 20th never rings, and `connect` reports no error for it.

A `queue:` or `call:` destination can't be combined with any other destination. Once a queued call has been bridged, the script does not continue past `connect`; the call hangs up when the bridge ends unless `execute_after_queue` is set. If no queued call is bridged, `connect_result` is `failed` and `result` runs.

`codecs` is a comma-separated string or an array of strings. Each SIP destination can set its own `headers`, `codecs`, and `session_timeout` (per-destination `headers` replace the top-level list). A header `name` is 3–256 characters and must start with `X-` or be `Privacy`, `P-Asserted-Identity`, or `User-to-User`. Names starting with `SignalWire`, `X-SignalWire`, `X-CID`, or `X-SW-Xregion` are reserved. The `X-` prefix and these name prefixes are matched case-insensitively. `value` can't be empty or contain line breaks.

`ringback: false` turns off SignalWire's ringback and passes the destination's early media through. `stop_all_on_reject` (default `false`) stops the other ringing destinations when one rejects and, after the `result` block runs, hangs up the caller. `true` matches `busy` and `decline`; use a non-empty array of `busy`, `decline`, and `noAnswer` to include `noAnswer`.

**Variables set** (on the leg that issued `connect`, which keeps its `vars` across the bridge): `connect_result` (`connected` \| `failed`), `connect_failed_reason`, `return_value` (same as `connect_result`). The issuing leg receives them when this document resumes (except queue bridges, above). A document on the dialed leg, including `confirm`, starts with empty `vars` and that leg's own `call`. `call.peer` is present on that leg and on `connect` status callbacks, including `disconnected`. SignalWire clears `call.peer` when this document resumes, so code after `connect` must not rely on it. See [Variables](#variables).

Docs: https://signalwire.com/docs/swml/reference/calling/connect

## Conferencing

### join_conference

Join an ad-hoc audio conference shared with RELAY and CXML calls.

Docs: https://signalwire.com/docs/swml/reference/calling/join-conference

| Property | Type / Default | Description |
|----------|----------------|-------------|
| `name` | string, required | Conference name |
| `muted` | boolean, `false` | Join muted |
| `beep` | string, `true` | Join/leave beep: `true`, `false`, `onEnter`, `onExit` |
| `start_on_enter` | boolean, `true` | This participant can start the conference, once `min_participants` is also reached |
| `end_on_exit` | boolean, `false` | End the conference when this participant leaves |
| `wait_url` | string | Fetched with GET while waiting for the conference to start. Default hold music if unset; `""` plays silence |
| `max_participants` | integer | Maximum participants. Set when the conference is created. See [Gotchas](#gotchas) |
| `min_participants` | integer, `2` | Participants required before the conference starts (1 up to `max_participants`). A single participant with `start_on_enter` can start it when this is `1` |
| `emit_call_quality` | boolean, `false` | When `true`, send `participant-call-quality` when this participant leaves, if statistics are available. Include `leave` in `status_callback_event` |
| `record` | string, `do-not-record` | `do-not-record` or `record-from-start` |
| `region` | string | Hosting region: `global`, `us`, `eu`, `ch` |
| `trim` | string, `trim-silence` | `trim-silence` removes leading silence from the recording; `do-not-trim` keeps it |
| `coach` | string | Call SID of one in-progress participant. The coach hears the conference but is heard only by that participant (a whisper) |
| `status_callback_event` | string | Space-separated events to report: `start`, `end`, `join`, `leave`, `mute`, `hold`, `modify`, `speaker`, `announcement` |
| `status_callback_event_type` | string | Callback content type: `cxml`, `laml`, `relay` |
| `status_callback` | string | URL for status events |
| `status_callback_method` | string, `POST` | `GET` or `POST` |
| `recording_status_callback` | string | URL for recording status events |
| `recording_status_callback_method` | string, `POST` | `GET` or `POST` |
| `recording_status_callback_event` | string | `in-progress`, `completed`, `absent` |
| `recording_status_callback_event_type` | string | `cxml`, `laml`, `relay` |
| `stream` | object | Attach a WebSocket stream to the conference (below) |

`stream` sub-object: `url` (required, `wss://` only), `name`, `codec` (`PCMU`; other values must be allowed for your project), `status_url`, `status_url_method` (`POST` default), `realtime` (boolean, accepted, default `false`; **has no effect** on conference streams), `authorization_bearer_token`, `custom_parameters` (key-value pairs delivered on connect).

**Variables set:** `join_conference_result` (`joined` \| `failed`). There is no `return_value`. The value is set when `join_conference` finishes, not at the moment the participant joins.

Status callbacks POST `calling.conference` events; `params.status` identifies the event (`conference-start`, `conference-end`, `participant-join`, `participant-leave`, `participant-mute`/`unmute`, `participant-hold`/`unhold`, `participant-speech-start`/`stop`, `participant-modify`, `participant-call-quality`, `record-start`/`pause`/`resume`/`stop`). `participant-call-quality` is sent only when this participant joined with `emit_call_quality` and `status_callback_event` includes `leave`. `conference-end` and `record-stop` include `recording_url`, `recording_duration`, `recording_file_size` when a recording exists.

```yaml
version: 1.0.0
sections:
  main:
    - join_conference:
        name: "team_meeting"
        beep: "onEnter"
        max_participants: 10
        record: "record-from-start"
        stream:
          url: "wss://example.com/conference-audio"
          codec: "PCMU"
          realtime: false
```

### join_room

Join a RELAY video room session by its `name` (the name the Video Room was created with), not its address. If no room has that name, `join_room` creates a new empty room and the caller waits alone in it.

Docs: https://signalwire.com/docs/swml/reference/calling/join-room

| Property | Type / Default | Description |
|----------|----------------|-------------|
| `name` | string, required | Video Room `name`, not its address. Allowed characters: `A-Z a-z 0-9 _ -` |

**Variables set:** `join_room_result` (`joined` \| `failed`).

```yaml
version: 1.0.0
sections:
  main:
    - join_room:
        name: my_room
```

## Transcription & Translation

### live_transcribe

Real-time transcription of the call, delivered to a webhook as it happens. Controlled by a single `action` property: a `start` object, the string `stop`, the string `summarize`, or a `summarize` object. `stop` and `summarize` are for active calls (via the Call Commands REST API, or SWML run by `transfer`/`execute` mid-call).

Docs: https://signalwire.com/docs/swml/reference/calling/live-transcribe. Guide: https://signalwire.com/docs/platform/voice/transcribe-calls

`action.start` properties:

| Property | Type / Default | Description |
|----------|----------------|-------------|
| `webhook` | string | URL receiving transcription events via POST. Basic auth embeddable: `username:password@url` |
| `lang` | string, required | Language to transcribe |
| `live_events` | boolean, `false` | When true, POST each utterance as soon as it's transcribed |
| `ai_summary` | boolean, `false` | Send an AI summary to the webhook when the session ends |
| `speech_timeout` | integer, `60000` | Speech recognition timeout (ms), min 1500 |
| `vad_silence_ms` | integer, `700` (Deepgram) / `500` (Google) | VAD silence time (ms). Omit or `0` uses the engine default |
| `vad_thresh` | integer, `400` | VAD threshold, range 0–1800 |
| `debug_level` | integer, `0` | Logging verbosity |
| `direction` | array, required | Legs to transcribe: `remote-caller`, `local-caller` |
| `speech_engine` | string, `deepgram` | `deepgram` or `google` |
| `ai_summary_prompt` | string | Prompt for the end-of-session summary only |
| `hints` | array | Words or phrases that help recognition, such as product names or jargon. Empty strings are ignored |

`action: stop` ends the session. `summarize` is the string `summarize` (the start webhook and the default on-demand prompt) or an object with optional `webhook` and `prompt`. `ai_summary: true` summarizes at session end, and `ai_summary_prompt` applies only to that summary.

Relay SDK: `call.live_transcribe` / `liveTranscribe` takes one action dict with exactly one key, `start`, `summarize`, or `stop`. In Python: `{"start": {"lang": "en-US", "direction": ["remote-caller", "local-caller"], "webhook": "https://example.com/transcription-events", "live_events": True}}`. JSON and TypeScript use `true`. `stop` is `{"stop": {}}`. An empty `summarize` object uses the start webhook and the default on-demand prompt.

```yaml
version: 1.0.0
sections:
  main:
    - answer: {}
    - live_transcribe:
        action:
          start:
            webhook: 'https://example.com/webhook'
            lang: en
            live_events: true
            direction: [remote-caller, local-caller]
            speech_engine: deepgram
```

Every event is an HTTP POST to the `webhook` URL. Tell them apart by `channel_data.content_disposition`. `call_info.content_disposition` is `post_data` on all three.

| `content_disposition` | When | Payload |
|---|---|---|
| `transcribe.utterance` | One utterance, when `live_events` is true. Each direction listed in `direction` sends its own events. | `utterance.role`, `utterance.content`, `utterance.lang`, `utterance.timestamp` (Unix microseconds), `utterance.utterance_id`, and `confidence` |
| `transcribe.live_summarize` | The summary from `summarize`. Posted to `summarize.webhook`, or to the start webhook when that is unset. | `conversation_summary`, `conversation_log` |
| `transcribe.conversation_log` | Once when the session ends, whether you stopped it or the call ended. | Full `conversation_log`, `metrics` (session totals), and `conversation_summary` when `ai_summary` is true and a summary was produced |

`role` is `remote-caller` or `local-caller`. `utterance.confidence` (0–1) is omitted when it is 0 or the engine reported none. The utterance event's top-level `confidence` is that score or `null`, and it is present when the score is 0. On `transcribe.live_summarize`, `conversation_summary` is `Error creating summary` when no summary could be produced. `conversation_log` entries are in spoken order: `role`, `content`, optional `confidence`, optional `language`. `metrics` is `total_utterances`, `remote_caller_turns`, `local_caller_turns`, `remote_caller_words`, `local_caller_words`, optional `remote_caller_avg_confidence` and `local_caller_avg_confidence`, and optional `first_utterance_ts` and `last_utterance_ts` (Unix microseconds). `channel_data` also includes `call_id` and `content_type` (`text/json`).

`live_transcribe` and `ai_sidecar` can run on the same call. A call can have only one sidecar.

### live_translate

Real-time translation of the call. For each side listed in `direction`, that person's own voice is muted and the translation is played in its place. A side left out passes through untouched. Results go to a webhook. Same `action` pattern as `live_transcribe` (`start` / `stop` / `summarize`), plus an `inject` action. `start` returns immediately and the call continues. The `local-caller` side has audio only once another party is on the call.

Docs: https://signalwire.com/docs/swml/reference/calling/live-translate. Guide: https://signalwire.com/docs/platform/voice/translate-calls

`action.start` — everything in `live_transcribe`'s start table except `lang` and `hints` (`live_events` posts one event per spoken utterance, with both languages in that event), plus:

| Property | Type / Default | Description |
|----------|----------------|-------------|
| `from_lang` | string, required | One of the two languages. `from_voice` speaks it. Which side speaks it depends on `direction` order |
| `to_lang` | string, required | The other language. `to_voice` speaks it |
| `from_voice` | string, `azure.en-US-RyanMultilingualNeural` | TTS voice for `from_lang`: lowercase engine, a dot, then the voice id (`azure.es-ES-ElviraNeural`, `elevenlabs.josh`) |
| `to_voice` | string, `azure.en-US-RyanMultilingualNeural` | TTS voice for `to_lang`, same form |
| `filter_from` | string | Tone filter for speech in `from_lang`. Rewrites the translation before it is spoken: `polite`, `rude`, `professional`, `shakespeare`, `gen-z`, or `prompt:` plus an instruction (`prompt:Use formal business language`) |
| `filter_to` | string | Same, for speech in `to_lang` |

`direction` is ordered. With `local-caller` first, `remote-caller` speaks `from_lang` and `local-caller` speaks `to_lang`. Listing `remote-caller` first swaps them. One side only: that side speaks `to_lang`, and the other person hears it in `from_lang`. `from_voice` always speaks `from_lang`; `to_voice` always speaks `to_lang`. A `start` missing `from_lang`, `to_lang`, or `direction`, or a `direction` of the wrong type or with an invalid entry, lets the document continue, and the call connects with no translation. Another `start` with the same languages, while a session is running, changes nothing; different languages restart the session. An unrecognized voice, including an engine prefix that is not lowercase, falls back to the default. The same language on both sides, with a filter, rewrites the spoken tone. With no filter, a same-language session repeats each person's words in the synthesized voice. The engine compares only the first two characters of the language code, so `en-US` to `en-GB` with no filter also repeats the words.

`action.inject` (`message`, `direction`: `remote-caller`/`local-caller`) inserts a message into the conversation, translated and spoken to the specified party — mid-call only.

Relay SDK: `call.live_translate` / `liveTranslate` takes one action dict with exactly one key, `start`, `summarize`, `inject`, or `stop`. `stop` is `{"stop": {}}`. REST passes the same action as `action` (Python) or the second argument (TypeScript): a `start`, `summarize`, or `inject` object, or the string `"stop"`. The platform accepts either stop form. An empty `summarize` object uses the start webhook and the default summary prompt.

```yaml
version: 1.0.0
sections:
  main:
    - answer: {}
    - live_translate:
        action:
          start:
            webhook: 'https://example.com/webhook'
            from_lang: en-US
            to_lang: es-ES
            live_events: true
            direction: [remote-caller, local-caller]
```

In that example `remote-caller` is first, so that side speaks `to_lang`.

Every event is an HTTP POST to the `webhook` URL. Tell them apart by `channel_data.content_disposition`.

| `content_disposition` | When | Payload |
|---|---|---|
| `translate.translate_utterance` | Once per spoken utterance, when `live_events` is true | `primary_utterance`, `secondary_utterance`, and `translate_data` |
| `translate.live_summary` | When you send `summarize`. Posted to `summarize.webhook`, or to the start webhook when that is unset. Translation continues | `primary_conversation_summary`, `secondary_conversation_summary`, `primary_conversation_log`, and `secondary_conversation_log` |
| `translate.conversation_log` | Once when the session ends, whether you stopped it or the call ended. Sent whenever `start` set a `webhook` | `primary_conversation_log`, `secondary_conversation_log`, `translate_data`, and both summaries when `ai_summary` is true and the summaries were produced |

`primary_` fields are the conversation in `from_lang`; `secondary_` fields are `to_lang`. An utterance has `role`, `lang`, `content`, and `utterance_id`, plus optional `confidence`, and among others `tokens`, `timestamp`, `char_count`, and `word_count`. A translated utterance or log entry carries `filter_type`: `preset`, `custom`, or `none`. `filter_value` is present only for `preset` and `custom`. An entry holding the original speech has no `filter_type`. `role` is the side that spoke. An event that fails to connect, gets no response within 10 seconds, or gets a `5xx` is retried up to three times. Only utterance events carry `utterance_id`, so use it to ignore repeated utterances; the other two events cannot be de-duplicated by it. Log entries are `role`, `language`, and `content`, plus optional `confidence`. A translated log entry also carries `filter_type` and, for `preset` and `custom`, `filter_value`. On an utterance event, and on the end-of-session event when it has no summaries, `translate_data` is an object keyed by role (`remote-caller`, `local-caller`). Each translated side has `from_language`, `to_language`, `to_voice`, `role`, and `position`, plus `translate_filter` when a filter is set. On the end-of-session event it is `null` if the first-listed side had nothing translated. When the end-of-session event carries summaries, `translate_data` is a flat object for the first-listed side only, with the same fields. `channel_data` also includes `call_id` and `content_type` (`text/json`). Keep `live_events` on. With it off, the end-of-session event can currently arrive unsigned.

### transcribe / transcribe_stop

`transcribe` transcribes the entire call in the background: execution continues immediately, and the transcript is delivered when the call ends. Only one transcription can be active on a call at a time. For real-time delivery use `live_transcribe` instead.

Docs: https://signalwire.com/docs/swml/reference/calling/transcribe and `/transcribe-stop`. Guide: https://signalwire.com/docs/platform/voice/transcribe-calls

| Property | Type / Default | Description |
|----------|----------------|-------------|
| `status_url` | string | URL receiving the transcript when the call ends: `calling.transcript.completed` (with `text`) or `calling.transcript.failed` |

**Variables set:** `transcribe_result` (`success` \| `failed` — whether it started), `transcribe_control_id`.

`transcribe_stop` (no parameters) stops the active background transcription early and sets a success/failure result variable.

```yaml
version: 1.0.0
sections:
  main:
    - transcribe:
        status_url: https://example.com/transcribe-status
    # ... later, to end it early:
    - transcribe_stop: {}
```

**Neither `transcribe` nor `transcribe_stop` takes a `control_id`.** The parameter was removed in March 2026; if you pass one it is ignored. This is a real difference between the SWML verb and the Relay method — the Relay form below *does* take one. *(The removal is not noted on the docs site.)*

**`transcribe` vs `live_transcribe`.** The names invite confusion and they do different jobs:

| | `transcribe` | `live_transcribe` |
|---|---|---|
| Delivery | Whole call, at the end | Real time, as speech is recognized |
| Configured by | `status_url` | `action.start` with `webhook`, `lang`, `live_events` |
| Use for | Records, QA review, post-call analytics | Live captions, agent assist, anything reacting mid-call |

The docs put it plainly: *"Transcribe the entire call in the background. Use live_transcribe for real-time transcription."*

**Relay form** — over the [calling commands endpoint](fabric-relay.md#calling-commands-over-http). Unlike the SWML verb, this one takes a `control_id`:

```json
{ "command": "calling.transcribe", "id": "<call-uuid>",
  "params": { "control_id": "transcribe-control-1", "status_url": "https://example.com/transcribe-status" } }

{ "command": "calling.transcribe.stop", "id": "<call-uuid>",
  "params": { "control_id": "transcribe-control-1" } }
```

**Status callback payload** (`/docs/apis/rest/webhooks/transcribe-status-callback`):

| Field | Type | Notes |
|-------|------|-------|
| `event_type` | enum | `calling.transcript.completed` or `calling.transcript.failed` |
| `timestamp` | double | Unix seconds |
| `project_id` / `space_id` | string | |
| `params.id` | string | Transcript identifier |
| `params.call_id` | string | |
| `params.segment_id` | string | Which call leg was transcribed |
| `params.text` | string, optional | Omitted when there is no transcribed text |

These are advisory, best-effort notifications — delivery can be delayed. Do not build a flow that blocks on one arriving promptly.

## Audio Processing

### denoise / stop_denoise

`denoise` (no parameters) starts noise reduction on the call; `stop_denoise` (no parameters) stops it.

Docs: https://signalwire.com/docs/swml/reference/calling/denoise and `/stop-denoise`

**Variables set:** `denoise_result` — `on` \| `failed` after `denoise`, `off` after `stop_denoise`.

```yaml
version: 1.0.0
sections:
  main:
    - answer: {}
    - denoise: {}
    - play: { url: 'say: Denoising ${denoise_result}' }
    - stop_denoise: {}
```

## Media Streaming & Taps

### stream / stop_stream

`stream` streams call audio to a WebSocket endpoint in the background; execution continues immediately. Runs until `stop_stream` or call end. Multiple simultaneous streams are allowed — give each its own `control_id`.

Docs: https://signalwire.com/docs/swml/reference/calling/stream and `/stop-stream`

| Property | Type / Default | Description |
|----------|----------------|-------------|
| `url` | string, required | Secure WebSocket URI (`wss://`) |
| `control_id` | string, auto-generated | Identifier for this stream (used by `stop_stream`); must be unique among active streams |
| `name` | string | Friendly name, included in status events |
| `track` | string, `inbound_track` | `inbound_track` (what the caller says), `outbound_track` (what the caller hears), `both_tracks` |
| `codec` | string, `PCMU` | `PCMU` (8 kHz G.711 µ-law), `L16@16000h` (16-bit linear PCM at 16 kHz), `L16@24000h` (16-bit linear PCM at 24 kHz). Use `L16@16000h` or `L16@24000h` when the speech model expects linear PCM; always include the rate, otherwise it may be rejected. A bare `L16` is 8 kHz. A stream can't carry more detail than the call, so streaming an 8 kHz call at 16 kHz only resamples. If SignalWire doesn't accept the codec, the stream doesn't start |
| `status_url` | string | URL for `calling.call.stream` status events (`params.state`: `streaming`, `finished`) |
| `status_url_method` | string, `POST` | `GET` or `POST`. Has no effect: status events are always POST |
| `authorization_bearer_token` | string | Bearer token sent in the `Authorization` header on WebSocket connect |
| `custom_parameters` | object | Key-value pairs included in the first WebSocket message |

**Variables set:** `stream_result` (`success` \| `failed`), `stream_control_id`.

`stop_stream` takes an optional `control_id` (default: stops the most recently started stream, read from `stream_control_id`) and sets `stop_stream_result` (`success` \| `failed`).

```yaml
version: 1.0.0
sections:
  main:
    - stream:
        url: wss://example.com/audio-stream
        name: live-transcription
        track: both_tracks
        custom_parameters:
          customer_tier: gold
    # ...
    - stop_stream: {}
```

**`stream` is one-way.** Audio leaves the call and nothing comes back. For a bidirectional media stream — the equivalent of Twilio's bidirectional Media Streams — use `connect` with a `stream:` destination instead:

```yaml
- connect:
    to: "stream:wss://example.com/audio"
    codec: PCMU          # PCMU (default); other values must be allowed for your project
    realtime: true       # defaults to false — this is what makes it bidirectional
    authorization_bearer_token: my-token
    custom_parameters:
      user_id: "12345"
```

That form makes the WebSocket a call leg, so audio flows both ways. Shipped January 2026, in both SWML and Relay. **Note `realtime` defaults to `false`** — omitting it gives you a stream leg that does not carry audio back.

Choosing between them: use `stream` to observe (transcription, compliance capture, analytics) while the call continues its SWML; use `connect: stream:` when the far end is a participant that needs to talk back (a voice bot, a translation bridge).

Concurrent streams, taps, transcriptions, recordings, and detectors share one per-call cap: see [Gotchas](#gotchas).

**Relay form** — the same operation over the [calling commands endpoint](fabric-relay.md#calling-commands-over-http):

```json
{ "command": "calling.stream", "id": "<call-uuid>",
  "params": { "control_id": "stream-control-1", "url": "wss://example.com/stream", "track": "inbound_track" } }

{ "command": "calling.stream.stop", "id": "<call-uuid>",
  "params": { "control_id": "stream-control-1" } }
```

### tap / stop_tap

`tap` starts a background media tap, streaming call audio over WebSocket or RTP to a URI you control.

Docs: https://signalwire.com/docs/swml/reference/calling/tap and `/stop-tap`

| Property | Type / Default | Description |
|----------|----------------|-------------|
| `uri` | string, required | Tap destination: `rtp://IP:port`, `ws://example.com`, or `wss://example.com` |
| `control_id` | string, auto-generated | Identifier for this tap (used by `stop_tap`) |
| `direction` | string, `speak` | `speak` (what the party says), `listen` (what the party hears), `both` |
| `codec` | string, `PCMU` | `PCMU` or `PCMA` |
| `rtp_ptime` | integer, `20` | Packetization time (ms) for `rtp://` URIs |
| `status_url` | string | URL for `calling.call.tap` status events (`params.state`: `tapping`, `finished`) |

**Variables set:** `tap_uri`, `tap_result` (`success` \| `failed`), `tap_control_id`, `tap_rtp_src_addr`, `tap_rtp_src_port` (RTP only), `tap_ptime`, `tap_codec`, `tap_rate`.

`stop_tap` takes an optional `control_id` (default: last tap started, read from `tap_control_id`) and sets `stop_tap_result`.

```yaml
version: 1.0.0
sections:
  main:
    - tap:
        uri: wss://example.com/tap
    # ...
    - stop_tap: {}
```

### stop_record_call

Stop an active background recording started with `record_call`.

Docs: https://signalwire.com/docs/swml/reference/calling/stop-record-call

| Property | Type / Default | Description |
|----------|----------------|-------------|
| `control_id` | string, default: last recording started | Identifier of the recording to stop (reads `record_control_id` when omitted) |

**Variables set:** `stop_record_call_result` (`success` \| `failed`).

```yaml
- stop_record_call:
    control_id: my-recording-id
```

## Fax

### send_fax

Send a PDF as a fax.

Docs: https://signalwire.com/docs/swml/reference/calling/send-fax

| Property | Type / Default | Description |
|----------|----------------|-------------|
| `document` | string, required | URL of the PDF to fax |
| `header_info` | string | Text added to the fax header |
| `identity` | string, default: caller ID number | Station identity to report |
| `status_url` | string | URL for `calling.call.fax` status events (`finished` result plus per-`page` progress events) |

**Variables set:** `send_fax_document`, `send_fax_identity`, `send_fax_remote_identity`, `send_fax_pages`, `send_fax_result_code`, `send_fax_result_text`, `send_fax_result` (`success` \| `failed`).

```yaml
version: 1.0.0
sections:
  main:
    - send_fax:
        document: https://example.com/fax_to_send.pdf
    - execute:
        dest: 'https://example.com/handle_outgoing_fax_result'
```

### receive_fax

Receive a fax being delivered to this call.

Docs: https://signalwire.com/docs/swml/reference/calling/receive-fax

| Property | Type / Default | Description |
|----------|----------------|-------------|
| `status_url` | string | URL for `calling.call.fax` status events (same shape as `send_fax`, direction `receive`) |

**Variables set:** `receive_fax_document` (URL of the received document), `receive_fax_identity`, `receive_fax_remote_identity`, `receive_fax_pages`, `receive_fax_result_code`, `receive_fax_result_text`, `receive_fax_result` (`success` \| `failed`).

```yaml
version: 1.0.0
sections:
  main:
    - receive_fax: {}
    - execute:
        dest: 'https://example.com/handle-fax'  # POSTed with receive_fax_* vars set
```

## SIP

### sip_refer

Send a SIP REFER to a SIP call, asking the recipient to INVITE another SIP URI.

Docs: https://signalwire.com/docs/swml/reference/calling/sip-refer

| Property | Type / Default | Description |
|----------|----------------|-------------|
| `to_uri` | string | SIP URI to REFER to. At least one of `to_uri` or `to` is required. When both are set, `to_uri` wins unless it is empty after variable expansion |
| `to` | string | Alias for `to_uri`, used when `to_uri` is unset or empty after variable expansion |
| `status_url` | string | URL for `calling.call.refer` status events |
| `username` | string | SIP authentication username |
| `password` | string | SIP authentication password |

**Variables set:** `sip_refer_to` (the URI the recipient is to INVITE), `sip_refer_result` (`success` \| `cancel` \| `noAnswer` \| `busy` \| `error`), `sip_refer_response_code` (response to the REFER request), `sip_refer_to_response_code` (INVITE response to the recipient). There is no `return_value`. `success` does not by itself confirm that the refer target answered (also reported when the device sent no NOTIFY, the call ended early, or the target was still ringing after two minutes). After `success`, the app must hang up SignalWire's leg.

```yaml
version: 1.0.0
sections:
  main:
    - sip_refer:
        to_uri: 'sip:alice@example.com'
    - switch:
        variable: sip_refer_result
        case:
          "success":
            - hangup: {}
          "busy":
            - play: { url: 'say: That line is busy.' }
          "noAnswer":
            - play: { url: 'say: No answer.' }
          "cancel":
            - hangup: {}
        default:
          - play: { url: 'say: The transfer failed.' }
```

## Payments

### pay

Secure payment processing during a call: collects card details from the caller via DTMF, then POSTs them to a `payment_connector_url` you host. Your server charges the card through your processor (Stripe, Braintree, etc.) and returns the result. A positive `charge_amount` runs a **charge**; `charge_amount: "0"` (or omitted) runs **tokenization**, returning a stored-payment token instead.

Docs: https://signalwire.com/docs/swml/reference/calling/pay

| Property | Type / Default | Description |
|----------|----------------|-------------|
| `payment_connector_url` | string, required | HTTPS URL (or a variable that resolves to one) POSTed with the gathered payment details; must return the transaction result |
| `charge_amount` | string | Amount to charge (float as string, no currency prefix). `0`/omitted = tokenization |
| `currency` | string, `usd` | ISO 4217 currency code |
| `description` | string | Custom payment description passed in the request |
| `input` | string, `dtmf` | Collection method (`dtmf` only). While entering, `#` submits immediately, `*` cancels |
| `language` | string, `en-US` | Prompt language |
| `max_attempts` | integer, `1` | Attempts per payment detail, from `1` to `3`. Values outside that range are ignored and `1` is used |
| `min_postal_code_length` | integer, `0` | Minimum postal code length |
| `parameters` | array of `{name, value}` | Custom key-value parameters forwarded to your processor |
| `payment_method` | string, `credit-card` | `credit-card` or `ach-debit` (routing number and account number) |
| `bank_account_type` | string, `consumer-checking` | Sent for `ach-debit`: `consumer-checking`, `consumer-savings`, or `commercial-checking` |
| `postal_code` | string, `"true"` | Quoted string. An unquoted boolean is rejected. `"true"` prompts; `"false"` (and `f`/`no`/`off`/`disabled`/`inactive`/`disallow`/`0`) skips. A value made only of digits is read as a number: nonzero prompts the caller and is not sent, zero skips. Only a value with a non-digit, such as `"K1A 0B1"`, is sent as the postal code |
| `prompts` | array | Custom prompts per step (below); defaults used for omitted steps |
| `security_code` | string, `"true"` | Quoted string. An unquoted boolean is rejected. `"true"` (and `t`/`yes`/`on`/`enabled`/`active`/`allow`, or a non-zero whole number) prompts; any other value turns the prompt off |
| `status_url` | string | URL POSTed on each status change (`calling.call.pay`) |
| `timeout` | integer, `5` | Seconds to wait for the next digit before validating. Values below `3` are ignored and `5` is used |
| `token_type` | string, `reusable` | `one-time` or `reusable` |
| `valid_card_types` | string, `visa mastercard amex` | Space-separated allowed card types (`visa`, `mastercard`, `amex`, `maestro`, `discover`, `jcb`, `diners-club`) |
| `voice` | string, `woman` | TTS voice for prompts |

Each `prompts[]` entry: `for` (step: `payment-card-number`, `expiration-date`, `security-code`, `postal-code`, `payment-processing`, `payment-completed`, `payment-failed`, `payment-canceled`), `play` (array of `{type: audio|tts|silence|ringtone, params}`; when present, even empty, it takes precedence), or `actions` (array of `{type: Say|Play, phrase}`, ignored when `play` is set), plus optional `attempt` (space-separated `"1"`, `"2"`, `"3"`, default `"1 2 3"`; counted per payment detail), `card_type`, and `error_type` filters (error types include `timeout`, `invalid-card-number`, `invalid-date`, `invalid-security-code`, `card-declined`, `bank-account-declined`, etc.). `payment-completed` plays on any HTTP `200` from the connector, including a decline, so check `pay_result`.

**Connector contract:** SignalWire POSTs `transaction_id`, `method` (`credit-card` or `ach-debit`), `cardnumber`, `cvv`, `expiry_month`, `expiry_year`, `postal_code` (card only), `routing_number`, `account_number`, `account_type` (ACH only), `chargeAmount`, `currency_code`, `token_type`, `description`. Respond `200` with `charge_id` for a charge or `token_id` for tokenization, not both — a body that includes `charge_id` is treated as a charge. A reply with only `token_id` is honored only when `charge_amount` is a plain zero. A non-`200` plays `payment-failed`. A `200` plays `payment-completed` even when the body is a decline or doesn't count as success; check `pay_result`.

**Variables set:** `pay_result` (`success` \| `too-many-failed-attempts` \| `payment-connector-error` \| `caller-interrupted-with-star` \| `relay-pay-stop` \| `caller-hung-up` \| `validation-error` \| `internal-error` \| `failed` \| `empty`) and `pay_payment_results` — nested object with `payment_token`, `payment_confirmation_code`, `payment_card_number` (redacted), `payment_card_type`, `payment_card_expiration_date`, `payment_card_security_code` (redacted), `payment_card_postal_code`, `payment_error`, `payment_error_code`, and `connector_error.{code,message}`. Access with dot notation: `${pay_payment_results.payment_token}`.

```yaml
version: 1.0.0
sections:
  main:
    - answer: {}
    - pay:
        charge_amount: '25.00'
        payment_connector_url: "https://example.com/process"
        max_attempts: 3
    - cond:
        - when: "pay_result == 'success'"
          then:
            - play:
                url: 'say: Confirmation code ${pay_payment_results.payment_confirmation_code}.'
        - else:
            - play: { url: 'say: Payment was not completed.' }
```

## DTMF

### send_digits

Send digit presses as DTMF tones.

Docs: https://signalwire.com/docs/swml/reference/calling/send-digits

| Property | Type / Default | Description |
|----------|----------------|-------------|
| `digits` | string, required | Digits to send. Valid: `0123456789*#ABCDWw` — `W` is a 1 s delay, `w` is a 500 ms delay |

**Variables set:** `send_digits_result` (`success` \| `failed`).

```yaml
- send_digits:
    digits: 'Ww1234#'
```

## Events

### user_event

Send custom events to the connected client on the call (commonly consumed by the Browser SDK). Useful for triggering client-side UI actions. The `WebRTCCall` receives them with `call.subscribe("user_event")`. Your data arrives in `event.params`. Call details such as `call_id`, `node_id`, and `segment_id` are added at the top level of `params`, so put your own fields under a key of your own to avoid collisions. The YAML example below arrives shaped like `{ "event_type": "user_event", "params": { "orderStatus": { "count": 42, "active": true }, "call_id": "<CALL_ID>", "node_id": "<NODE_ID>", "segment_id": "<SEGMENT_ID>" } }` (other call fields may also appear).

```js
call.subscribe("user_event").subscribe((event) => {
  const { count, active } = event.params.orderStatus;
});
```

Docs: https://signalwire.com/docs/swml/reference/calling/user-event

| Property | Type / Default | Description |
|----------|----------------|-------------|
| `event` | object, required | Any valid JSON object mapping event names to values |

```yaml
version: 1.0.0
sections:
  main:
    - user_event:
        event:
          orderStatus: { count: 42, active: true }
```

## Call Commands

### execute_rpc

Send a call-control command to another call in the same project, or start a new outbound call with `dial`. The commands are the REST Calling API's Send call commands, named without the `calling.` prefix, for example `ai_message`, `ai_hold`, `ai_unhold`, `user_event`, `transfer`, or `dial`. The script continues with the next method whether or not the command succeeds. `execute_rpc` doesn't answer the call, so it can run before `answer`.

Docs: https://signalwire.com/docs/swml/reference/calling/execute-rpc. Send call commands: https://signalwire.com/docs/apis/rest/calls/call-commands

| Property | Type / Default | Description |
|----------|----------------|-------------|
| `method` | string, required | Command to run |
| `call_id` | string | Call to send the command to. Every command except `dial` needs it. Omit it for `dial`, which starts a new call and can't target an existing one |
| `node_id` | string, optional | Node handling the target call, as reported in that call's events. SignalWire finds the call from `call_id` when this is omitted |
| `params` | object, optional | Command parameters. For every command except `dial`, the same `params` as that command on Send call commands. For `dial`, pass `devices` (the new call's destination) and, optionally, `dest_swml` (SWML document or URL run on the new call when it's answered); `dial` also accepts the other optional Relay `calling.dial` params, such as `tag`, `timeout`, `max_price_per_minute`, and `send_digits` |

Variable references anywhere in `execute_rpc`, including inside `params`, are expanded before the command is sent.

**Variables set:** `last_api_code` (string: `200` when the command was accepted, otherwise an error such as `400` for an invalid command or parameters, or `404` when the call wasn't found), `last_api_message` (a short description of the result).

```yaml
version: 1.0.0
sections:
  main:
    - execute_rpc:
        method: ai_message
        call_id: 6a1f8c2e-4b7d-4e0a-9c3f-2d8e5b1a7c90
        params:
          role: system
          message_text: No agent is available. Offer to take a message.
```

## Control Flow

### cond

Execute a sequence of instructions based on JavaScript conditions. Takes an array of `{when, then}` objects, with one optional trailing `{else}`.

Docs: https://signalwire.com/docs/swml/reference/calling/cond

| Property | Type / Default | Description |
|----------|----------------|-------------|
| `when` | string, required | JavaScript condition to evaluate |
| `then` | array, required | SWML methods to run when the condition is `true` |
| `else` | array | SWML methods to run when no `when` matched |

**Warning:** the `when` string already has direct access to all document variables as JavaScript. Do **not** use the `${...}` substitution operator inside it — that can produce inconsistent behavior:

```
❌ when: "${call.type.toLowerCase() == 'sip'}"
❌ when: "${prompt_value} == 1"
✅ when: "call.type.toLowerCase() == 'sip'"
✅ when: "prompt_value == 1"
```

```yaml
version: 1.0.0
sections:
  main:
    - cond:
        - when: call.type.toLowerCase() == 'sip'
          then:
            - play: { url: "say: You're calling from SIP." }
        - when: call.type.toLowerCase() == 'phone'
          then:
            - play: { url: "say: You're calling from a phone." }
        - else:
            - hangup: {}
```

### goto / label

`label` marks a point in a section (`- label: foo`); `goto` jumps to a label **within the same section**, optionally gated by a condition and always capped by `max`.

Docs: https://signalwire.com/docs/swml/reference/calling/goto and `/label`

| Property (`goto`) | Type / Default | Description |
|-------------------|----------------|-------------|
| `label` | string, required | Label in the current section to jump to |
| `when` | string | JavaScript condition; jump only if `true`. Omitted = unconditional |
| `max` | integer \| string, `100` | Max jumps to this label (1–100). An integer, or a variable such as `${vars.max_retries}` that resolves to a count in that range. Also bounded by the per-call jump limit in [Gotchas](#gotchas) |

The jump count belongs to the **target label**, shared by every `goto` that jumps there. Each `goto` compares its own `max` against that shared count. Once the count reaches `max`, the jump is skipped and execution continues with the next method. With `max: 3` the labeled block runs 4 times total (1 initial pass + 3 jumps), then execution falls through. That fall-through is only the per-label cap; the per-call jump limit in [Gotchas](#gotchas) hangs the call up instead. Combine with `when` for a conditional retry loop:

```yaml
version: 1.0.0
sections:
  main:
    - label: menu
    - prompt:
        play: 'say: Press 1 to continue'
        max_digits: 1
    - goto:
        label: menu
        when: prompt_value !== '1'   # plain JS — no ${}
        max: 3                        # cap retries; falls through after 3 jumps
    - play: { url: 'say: Continuing.' }
```

### request

Send a GET, POST, PUT, or DELETE request to a remote URL, optionally saving a parsed JSON response as variables.

Docs: https://signalwire.com/docs/swml/reference/calling/request

| Property | Type / Default | Description |
|----------|----------------|-------------|
| `url` | string, required | Target URL; basic auth embeddable as `username:password@url` |
| `method` | string, required | `GET` \| `POST` \| `PUT` \| `DELETE` |
| `headers` | object | Valid: `Accept`, `Authorization`, `Content-Type`, `Range`, and custom `X-` headers |
| `body` | string \| object | Request body; set `Content-Type` explicitly (else inferred) |
| `connect_timeout` | number, `0` | Max seconds to wait for a connection (0 = none) |
| `timeout` | number, `0` | Max seconds to wait for a response (0 = none) |
| `save_variables` | boolean, `false` | Store parsed JSON response fields as variables |

**Variables set:** `request_url`, `request_result` (`success` \| `failed`), `return_value` (same as result), `request_response_code`, `request_response_headers.<lowercase-name>` (max 64 headers), `request_response_body` (raw, 64 KB limit), and — with `save_variables` — `request_response.<field>` for each JSON field (nested paths work, e.g. `request_response.number.home`).

```yaml
version: 1.0.0
sections:
  main:
    - request:
        url: 'https://api.example.com/todos/1'
        method: GET
        save_variables: true
        timeout: 10
    - play:
        url: 'say: the title is ${request_response.title}'
```

### return

Return from an `execute` subroutine (or exit the script when not in one). The value can be any type and lands in `return_value` in the caller's context; `execute`'s `on_return` runs after the return.

Docs: https://signalwire.com/docs/swml/reference/calling/return

```yaml
version: 1.0.0
sections:
  main:
    - execute:
        dest: fn_that_returns
        on_return:
          - play: { url: 'say: returned ${return_value}' }
  fn_that_returns:
    - return: hello   # or `return: {}` for no value; arrays/objects allowed
```

### unset

Unset variables set by `set` or as a byproduct of other methods (e.g. `record`). Takes a single variable name (string) or an array of names. Referencing an unset variable afterward is an error.

Docs: https://signalwire.com/docs/swml/reference/calling/unset

```yaml
- unset: num_var
# or
- unset:
    - systems
    - name
```

## Amazon Bedrock

### amazon_bedrock

Create an Amazon Bedrock voice agent on the call — the Bedrock counterpart to the `ai` method, with the same overall shape: `prompt` (text or POM, plus tuning params like `temperature`/`top_p` and a Bedrock `voice_id` such as `tiffany`), `post_prompt` and `post_prompt_url` (end-of-session summary callback with the full call log, SWAIG log, and token counts), `SWAIG` (functions, includes, defaults), `params`, and `global_data`. Function webhooks are signed with the project's signing key. The summary sent to `post_prompt_url`, and the `summarize_conversation` request, are not. Embed basic auth in those URLs.

Docs: https://signalwire.com/docs/swml/reference/calling/amazon-bedrock — for building Bedrock agents with the Agents SDK, see [reference/sdk/bedrock-agent.md](../reference/sdk/bedrock-agent.md).

```yaml
version: 1.0.0
sections:
  main:
    - amazon_bedrock:
        post_prompt_url: https://example.com/my-api
        prompt:
          voice_id: tiffany
          text: |
            You are a helpful assistant. Ask the user for their name,
            then use the appropriate function to answer their question.
        post_prompt:
          text: Summarize the conversation.
        SWAIG:
          defaults:
            web_hook_url: https://example.com/my-webhook
          functions:
            - function: get_weather
              description: Get the current weather for a location.
              parameters:
                type: object
                properties:
                  location: { type: string, description: City name. }
```

## Messaging SWML

The Messaging flavor of SWML handles inbound SMS/MMS and RCS. For an RCS agent, `reply` takes `body` or `content` (not both) and sends files as `content` type `media`; see [RCS](messaging.md#rcs). Documents use the same `version`/`sections`/`main` shape, but variables use `%{...}` only, the inbound message is exposed on the `message` scope (`%{message.from}`, `%{message.body}`, `%{message.media[0].url}`), and the method set is:

| Method | Purpose |
|--------|---------|
| `receive` | Accept the inbound message without replying (no-op acknowledgment; no parameters) |
| `reply` | Create and send an outbound message in response (below) |
| `request` | HTTP request to an external URL; failures are soft — they set `request_result` but don't stop execution |
| `transfer` | Tail-call to a new SWML document fetched from a URL (`dest` must be a URL; does not return) |
| `execute` | Call a named section as a subroutine (section names only — no URLs in the messaging context) |
| `return` | Return from a subroutine (value → `return_value`); in `main`, stops execution |
| `goto` | Jump to a `label` in the current section (retry loops; doesn't cross subroutine boundaries) |
| `label` | Mark a jump target; unique within the section |
| `switch` | Branch on a variable's value with optional text transforms — keyword handling |

Docs URL pattern: `https://signalwire.com/docs/swml/reference/messaging/<method>`.

### reply

Sends an outbound message in response to the inbound one. Does **not** end execution — later steps still run after the reply is queued. Accepts three shapes: a bare string (used as the body, sent back to the sender), an object, or an inline `switch`.

Object form:

| Property | Type / Default | Description |
|----------|----------------|-------------|
| `body` | string | Text body. Required when `media` is not set, and not used with RCS `content` |
| `content` | object | RCS rich content. For an RCS agent, set `body` or `content`, not both. Send files as `content` with `type: media`; `media` is not supported |
| `media` | array | Media URLs to attach (converts to MMS, max 8). Required if no `body`. Not supported for RCS |
| `to` | string | Destination in E.164 format (default: inbound `from`). For RCS, a US number |
| `from` | string | Sending number or short code, which must be owned by your project with messaging capability, or for RCS another agent in the same Project (default: inbound `to`) |
| `status_url` | string | Delivery status callback URL for the **outbound reply** (fires independently after the document completes) |

Inline `switch` form: `{switch: {variable, transform, case, default}}` — `variable` is a path without the `%{}` wrapper (e.g. `message.body`), `transform` is one of `lowercase`, `uppercase`, `trim`, `lowercase_trim`, `uppercase_trim`, and each `case`/`default` value is either a body string or a full reply object. Don't set `body`/`media`/`to`/`from`/`status_url` alongside an inline `switch` — put them inside the case values. If no case matches and no `default` exists, the step fails and execution stops.

**Variables set:** `reply_result` (`queued` \| `failed`), `reply_message_id` (ID of the outbound message; absent on failure). Both reflect the most recent reply.

### receive

Accepts the inbound message and does nothing else — an explicit no-op. No parameters, no variables.

### Complete example

```yaml
version: 1.0.0
sections:
  main:
    - reply:
        switch:
          variable: message.body
          transform: lowercase_trim
          case:
            help: "Reply STOP to unsubscribe, or visit https://example.com/help."
            stop: "You've been unsubscribed."
            menu:
              body: "Here's our menu."
              media:
                - "https://example.com/menu.pdf"
          default: "Thanks for your message, %{message.from}!"
```

## Variables

Docs: https://signalwire.com/docs/swml/reference/variables

- **Syntax:** wrap a variable path in `${...}` or `%{...}` inside any string value. In **Calling** documents the two are interchangeable; **Messaging** documents accept `%{...}` only. If the placeholder body isn't a plain path (operators, method calls), it's evaluated as a JavaScript expression. Unset-but-valid paths resolve to an empty string.
- **Scopes:** `call` (Calling) / `message` (Messaging) hold the inbound webhook fields (`${call.from}`, `%{message.body}`); `params` holds subroutine/handoff parameters; `vars` holds values you `set` (and method output variables); `envs` (Calling only) holds environment values. Bare output variables like `prompt_value` or `detect_result` are also readable directly.
- **Per leg:** Calling `vars` and `call` belong to the leg running the document. They persist across sections, `execute`, and `transfer` on that leg, and they do not cross to another leg. A document on the leg `connect` dialed, such as `confirm`, starts with empty `vars` and its own `call` (`call_id`, `from`, `to`, `direction`; a B-leg has `parent` and usually `peer` pointing at the A-leg). The leg that issued `connect` keeps its vars and, when the document resumes, receives that method's outputs (see [`connect`](#connect)). `call.peer` is present on the dialed leg and on `connect` status callbacks, including `disconnected`. SignalWire clears `call.peer` when the document resumes after `connect`. Docs: https://signalwire.com/docs/platform/voice/call-legs and https://signalwire.com/docs/swml/reference/calling
- **Nested data:** dot notation for objects, zero-based brackets for arrays — `${user.address.city}`, `${employees[0].name}`, `%{message.media[0].url}`.
- **Deployment:** serverless (Dashboard-hosted) documents are substituted at runtime by SignalWire; server-based documents can either return SWML containing placeholders (SignalWire substitutes) or read `call`/`vars`/`envs`/`params` from the webhook POST body and substitute server-side before responding.

## Gotchas

Some of these behaviors are not on the docs site.

- **Jump limit.** A call is limited to 32 combined `transfer` and `goto` jumps, and 8 in a row without caller input. Past either limit the call is hung up, not passed on to the next method, so a `goto` `max` above 32 can't be honored.
- **Concurrent operations.** A call runs at most 10 control-based operations at once (a default), shared across streams, taps, transcriptions, recordings, and detectors. Going over fails with `Too many concurrent operations`, so a call already running a recording and two taps has fewer stream slots than you'd expect. Reusing a `control_id` that is still active fails with `Duplicate control_id`.
- **Relay device cap.** Relay `dial` and `call.connect` dial at most 20 devices in total, like SWML `connect`. Each device past the 20th is skipped and reported as `Too many devices` in `message_data`.
- **`join_conference.max_participants`.** The docs give 250 as the default and maximum. The platform applies 100000 when it is unset, and resets values below 2 or above 100000 to 100000, so set it explicitly to cap the room.
- **No mustache templates.** `{{variable}}` is not SWML syntax. Use `%{...}` or `${...}`.
