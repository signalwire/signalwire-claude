# Voice AI

## Overview

Build conversational AI agents for phone calls using SignalWire's AI platform. This guide helps you choose the right approach and navigate to focused workflow documentation.

## Quick Navigation

| What you're doing | Read |
|-------------------|------|
| Choosing between SWML AI, SWAIG functions, the Agents SDK, and the sidecar | [AI Architecture Options](#ai-architecture-options) |
| Writing a simple agent in SWML | [SWML AI Basics](#swml-ai-basics), [Example: Complete Drive-Thru Agent](#example-complete-drive-thru-agent) |
| Deciding what code enforces and what the prompt only guides | [Patterns](ai-agent-patterns.md) |
| Writing the agent's prompt | [Prompting](ai-agent-prompting.md) |
| Giving the agent server-side functions, or gating one | [SWAIG](#swaig-signalwire-ai-gateway), [Functions](ai-agent-functions.md) |
| Building the agent with the Agents SDK | [SDK Basics](ai-agent-sdk-basics.md) |
| Choosing the agent's voice | [Voice Selection](#voice-selection) |
| The agent interrupts callers or leaves dead air | [Turn Taking](ai-agent-turn-taking.md) |
| Coaching a human agent on a live call | [AI Sidecar](ai-sidecar.md) |
| Reaching the agent by text | [AI Agent Chat](ai-agent-chat.md) |
| Deploying the agent | [Deployment](ai-agent-deployment.md) |
| Testing the agent | [Testing](ai-agent-testing.md) |
| Securing the agent: signed requests, card payments, transfers | [Security](ai-agent-security.md) |
| Seeing what the agent did on a call | [Debug Webhooks](ai-agent-debug-webhooks.md) |
| Estimating or capping what an agent costs | [AI Billing & Metering](#ai-billing--metering) |

## AI Architecture Options

### 1. SWML AI (Simplest)

Declarative AI configuration in SWML documents. Best for:
- Simple conversational IVR
- Quick prototypes
- No-code or low-code deployments

**→ Continue reading this page for SWML AI basics**

### 2. SWAIG Functions

Add server-side functions your AI can call during conversations. Best for:
- Database lookups
- External API integration
- Business logic integration
- State management

**→ See [SWAIG Functions](#swaig-signalwire-ai-gateway) below or [AI Agent Functions](ai-agent-functions.md).** Hold an irreversible function until a yes/no check passes: [Semantic gates](ai-agent-functions.md#semantic-gates).

### 3. AI Agents SDK (Most Powerful)

Full Python SDK for building stateful, complex AI agents. Best for:
- Complex multi-step workflows
- Advanced state management
- Multi-agent deployments
- Serverless deployments (Lambda, GCF, Azure)
- Integration with Python ML/AI libraries

**→ Go to [AI Agent SDK Basics](ai-agent-sdk-basics.md)**

### 4. AI Sidecar (Observer/Coach)

Real-time AI observer that watches a live call and coaches a human agent via callbacks — it never speaks on the call. Best for:
- Live sales coaching and compliance flagging
- Intent-based UI navigation for agent desktops
- Supervisor-on-shoulder workflows

**→ Go to [AI Sidecar](ai-sidecar.md)**

### Reaching an agent by text

The same agent definition can be chatted with over text instead of voice, via a JSON-RPC endpoint, and it's billed differently.

**→ Go to [AI Agent Chat](ai-agent-chat.md)**

### Quick Decision Tree

```
Need database/API access? → Use SWAIG or SDK
Need complex state management? → Use SDK
Need multi-agent architecture? → Use SDK
Need serverless deployment? → Use SDK
AI coaching a HUMAN agent (not talking to caller)? → Use ai_sidecar
Want simplest approach? → Use SWML AI
```

## SWML AI Basics

### Simple AI Agent (SWML)

```yaml
version: 1.0.0
sections:
  main:
    - answer: {}
    - ai:
        prompt:
          text: "You are a helpful customer service agent for Acme Corp. Answer questions about our products and services politely."
        post_prompt_url: "https://example.com/summary"
        voice: "elevenlabs.mark"
```

### AI Parameters

- **prompt**: System instruction for the AI (personality, role, guidelines). Required unless `agent` is set
- **agent**: ID of an AI agent saved in the Space. Use it instead of an inline configuration. Other `ai` properties next to it are ignored; if `prompt` is also set, the inline configuration runs and `agent` is ignored
- **post_prompt_url**: Where the end-of-call summary report is POSTed (optional). Not the SWAIG function endpoint — functions use `SWAIG` `web_hook_url`
- **post_prompt_auth_user/password**: HTTP Basic Auth for `post_prompt_url` (optional)
- **voice**: one `<engine>.<voice>[:model]` string, or an array of up to 8, when neither `languages` nor `multilingual` is set. With `languages` set, only this voice's engine prefix is read, as the engine the entries inherit. See [Voice Selection](#voice-selection)
- **fallback_voice**: one voice string, or an array of up to 8, tried after a language's own voices have all failed
- **params.double_turns**: `false` by default. A planning model (`double_turn_model` if set, otherwise `utility_model`, otherwise `ai_model`) reviews the turn before each reply. Cover the wait with `languages[].double_turn_fillers`
- **params.double_turn_model**: the model for that plan. No effect unless `double_turns` is true. An unrecognized name skips the plan, and the agent replies without one
- **params.visual_input**: How many of the caller's newest video frames `get_visual_input` sends (`true` = 1, or 1–5). Default `1`
- **params.video_blank_image**: HTTPS or HTTP URL of a PNG shown on a video call that has no avatar clips
- **params.barge_functions**: `false` by default. When `false`, functions are not executed while the user is speaking. See [Interruptions](ai-agent-turn-taking.md#interruptions-barge-in)
- **params.tts_number_format**: how the agent speaks phone numbers. `e164` (default, `+12345678901`; `e.164` is the same), `international` (`+1 234-567-8901`), `national` (`(234) 567-8901`), or `generic` (`234 567 8901`). An unrecognized value is ignored and `e164` is used
- **params.tts_pause_cap_ms**: longest pause that plays inside the agent's speech. Default `300`. Allowed `0`–`2000` (`0` plays the audio as the engine made it); a value outside that range is clamped. A quiet stretch between two sounds plays up to the cap and the rest is dropped. Quiet before the first sound and after the last is not played. Quiet is a 20 ms frame below about −45 dBFS, or digital silence. The cap applies to the platform's built-in TTS engines, such as ElevenLabs, Cartesia, Rime, OpenAI, Deepgram, and Azure, when they are not streaming. A voice with `streaming: true`, and the `polly`, `gcloud`, and `amazon` engines, play as made
- **params.turn_filler_volume**: how loud `languages[].turn_fillers` and `multilingual.turn_fillers` play, relative to the agent's voice as the caller hears it. Default `0.5` (half amplitude, −6 dB). `1` is the agent's own level; `0.25` is −12 dB. Allowed above `0` and up to `1`. A numeric string is read; any other value keeps the default. Levels are applied in whole dB, and a level at or below −50 dB is silence. Applies to text phrases and audio-file entries, and includes `ai_volume` on the platform's built-in engines, `gcloud`, and `amazon`
- **params.enable_end_call**: `true` by default. `false`, `0`, and the strings `"false"`, `"no"`, `"off"`, `"f"`, `"disabled"`, `"inactive"`, `"disallow"`, and `"0"` turn it off. Any other value, `1` included, leaves it on. Off, the model is not taught to hang up, an end-call marker it writes is removed from the spoken words and no hangup is queued, and a hangup tool call is refused. The call still ends when the caller hangs up, through a SWAIG `hangup`, `transfer`, or `stop`, or through `hard_stop_time`, `inactivity_timeout`, or `outbound_attention_timeout`
- **params.unavailable_function_response**: what the model is told when it calls a function that cannot run (switched off, used up, not in the current step, or an unknown name). Nothing runs. `${function}` is the name it called, `${tools}` the tools the request offered, `${steps}` the other steps in the current context that offer it (empty for an unknown name). Without this param, the model is told that nothing ran, which steps offer the function, and which tools are available
- **params.background_sounds**: `false` by default. When `true`, sounds in the caller's turn (dog barking, phone ringing, alarm, siren) are appended to the caller's words, each group once, in the order heard: `Yes. (background: dog barking, phone ringing)`. The note is part of the turn text. Sounds with no words after them do not start a turn or move the caller's timers
- **params.attention_timeout**: ms before the attention prompt. `0` disables; otherwise `1000`–`600000`. Default `5000`. A nonzero value below `end_of_speech_timeout` is raised to that timeout plus 1000 ms. Also accepts a [duration](#duration-values)
- **params.digit_timeout**: ms at the end of digit input. `1`–`29999`; any other value keeps the default `3000`. Also accepts a [duration](#duration-values)
- **params.hard_stop_time**: max time the agent stays active, as a [duration](#duration-values) in which a bare number is seconds. `"30m"`, `"30:00"`, and `"1800"` are 30 minutes; `"1h30m"` is 90 minutes. A string the duration rules refuse is read from its digits and colons with the letters `h`, `m`, and `s` dropped, so `"30ss"` is 30 seconds. A value that reads neither way sets no stop

These parameters are accepted and have no effect: `max_emotion`, `speech_timeout`, `verbose_logs`, `inner_dialog_synced`, `max_response_tokens`, `prompt.confidence`, `post_prompt.confidence`.

### Duration values

A timing parameter takes a number or a duration string. Units are `h`, `m`, `s`, and `ms` (case-insensitive, spaces allowed). They combine largest first, each at most once: `"1h30m"`, `"1.5s"`, `"1s500ms"`. A smaller unit before a larger one (`"30m1h"`) or a repeated unit (`"1m1m"`) is not a duration. A bare number after a unit is the next smaller unit (`"1h30"` is 1 hour 30 minutes). Clock form is `[[h:]m:]s`: `"1:30"` is 90 seconds, minutes and seconds up to `59`. Colons cannot mix with unit letters or decimals. A colon at the start or the end is ignored (`":30"` is 30 seconds); two colons side by side are not a duration. The result rounds to the nearest millisecond.

On a millisecond parameter, a number is milliseconds and a duration is converted, so `"1:30"` is `90000`. Any other string is read by its leading whole number (`"1500.25"` is `1500`; a word is `0`). `hard_stop_time` is the exception: a bare number is seconds, and the result is rounded to the nearest second. `tts_pause_cap_ms`, `cartesia_max_buffer_delay_ms`, and `semantic_gate_timeout_ms` are strict: a string must be a whole number or a duration with units (`"3000"`, `"2.5s"`, `"250ms"`). A bare decimal such as `"0.5"` keeps the default. A `cartesia_max_buffer_delay_ms` value out of range also keeps the default (default `500`, range `0`–`5000`). `tts_pause_cap_ms` clamps a number that is out of range. `semantic_gate_timeout_ms` drops a number's fraction and clamps an out-of-range result to `500`–`10000`.

### Voice Selection

Voice specs take the form `<engine>.<voice>[:model]` — for example `elevenlabs.mark:eleven_turbo_v2_5`. The engine part is what keeps your agent's voice stable. A voice that cannot be resolved is substituted and reported once per call as a `relay_script_voice_unresolved` warning (`calling.script.warning`); the document keeps running.

**Backup voices.** `ai.voice`, `languages[].voice`, `multilingual.languages[].voice`, and `fallback_voice` each take one voice string or an array of up to 8. The first voice speaks. When it fails to open, or fails during the call, the agent tries the rest of that array, then `fallback_voice`, then Cartesia Kurt (`cartesia.efa653e5-314d-46ca-9f90-70ac7d6ca71e`). Kurt is the last resort. ElevenLabs Mark speaks only when no voice is set. Put `elevenlabs.mark` in `fallback_voice` to try Mark before Kurt. A speaking field holds the voice plus up to 7 backups; `fallback_voice` holds up to 8. Further elements are dropped, and so is an element that is not a non-empty string. A string that holds a JSON array is read as that array. Only the first voice uses the entry's `model` and `params`. Name the engine on every element: an element after the first with no engine is Google Cloud when the name looks like a Google voice (`en-US-Neural2-C`), and ElevenLabs otherwise. A Google Cloud or Azure backup speaks the locale in its name; other backups speak the caller's language. A failed voice is not tried again, except Kurt, which is tried again on a fresh connection once the rest are used up. A voice that will not open is passed over at once. A streaming voice that goes silent mid-sentence is reopened once as the same voice without streaming. A voice that opens a reply's first sentence and sends no audio for 3 seconds is tried once more, then treated as failed. At each recovery the caller hears "Excuse me, I need to adjust something." (startup and most failures), "Sorry about that, let me get myself sorted out." (the engine fails while being sent text), or "One moment." (a streaming voice stalls). Each change fires a `calling.error` that names the failed voice and the voice that took over. The call ends with `voice_open_failed` when no voice opens, or `voice_unrecoverable` when voices keep failing without producing audio. That is after as many voice changes without audio as there are voices to try, plus one, and never fewer than 2. Audio from any voice resets that count. Text sent to a voice that failed before speaking it is not billed.

**`default_voice`.** Set this SWML variable before `ai` runs, for example with `set`. The method reads it once, at start. The value is one voice string, an array, an object keyed by language code, or text holding a JSON array or object. An object matches the exact code, then the base language (`es` for `es-MX`), then `default`. Keys match in any case. It fills `ai.voice` when the method has no `voice`, `languages`, or `multilingual` (looked up as `en-US`); each `languages[]` entry with no `voice`, by that entry's first `code`; each `multilingual.languages[]` entry with no `voice`; and a `multilingual` object that sets no `languages` (each key becomes an entry, `default` is the catch-all, a string or array becomes one catch-all entry, and the keys must be language codes the multilingual recognizer accepts). A voice set on the method wins over the variable, and the variable wins over Mark. With no voice from the method or the variable, a `languages[]` entry is skipped, and a `multilingual.languages[]` entry uses the catch-all voice. The variable does not fill `fallback_voice`.

**The default changed twice in two months:**

| Date | Change |
|------|--------|
| 2026-08-13 | A voice string with no engine prefix resolves against `elevenlabs` instead of `gcloud`. So a bare `"en-US-Neural2-F"` no longer reaches Google. |
| 2026-09-05 | An agent that specifies no `voice` at all now speaks with ElevenLabs "Mark". Mark is **included in the regular AI agent price** — not a premium add-on. |

The compiled defaults are now engine `elevenlabs`, voice `mark`.

That history is the argument for being explicit: an application relying on the default changes voice without a deploy. Sources: `/docs/platform/changelog/2026/8/13` and `/docs/platform/changelog/2026/9/5`.

**This is the AI agent default only.** The `play` and `prompt` verbs resolve voices through a separate mapping table and land on a different default. Any "what is the default voice" answer has to say which surface it means.

Set a voice via `voice` strings in SWML (`/docs/swml/reference/calling/ai/languages#use-voice-strings`) or `add_language()` in the SDKs (`/docs/server-sdks/guides/voice-language`). Audition voices at `/docs/platform/voice/tts`.

A string that works in `languages` can still be rejected by SWML `play`, Relay, and REST — see [Where a Voice String Works](../reference/sdk/voice-configuration.md#where-a-voice-string-works).

### utility_model

One parameter that changes the cost and latency profile of several background features at once.

`params.utility_model` names the model used for lightweight background work. **Defaults to whatever `ai_model` is set to** — so an agent on a large frontier model is running its background chores on that model too, while the caller waits.

Documented uses: redaction (`redact_prompt`), transcription cleanup (`auto_correct`), and `double_turns` planning (`double_turn_model` if set, otherwise `utility_model` if set, otherwise `ai_model`).

```yaml
- ai:
    prompt:
      text: "You are a support agent."
    params:
      ai_model: gpt-6-luna
      utility_model: gpt-4.1-mini    # background work runs here instead
```

The docs recommend a small fast model — `gpt-4o-mini` or `gpt-4.1-mini` — because these tasks run on the caller's clock.

**A typo here is invisible.** An unrecognized `utility_model` name is silently ignored and the main model is used instead. No error is raised, nothing appears in your logs, and the only symptom is that the latency win you expected never materializes. Copy the model name; do not type it from memory. That silent ignore is only for `utility_model`. A conversation model that is not on the list below runs as `gpt-4o-mini` and the call gets `model_substituted`.

### Models

`prompt.model` is the conversation model. `params.ai_model` is used when `prompt.model` is not set, and defaults to `gpt-4o-mini`. `post_prompt.model` writes the summary; when omitted, the agent's model is used.

Supported names: `gpt-4o-mini`, `gpt-4.1-mini`, `gpt-5-mini`, `gpt-5-nano`, `gpt-5.4-mini`, `gpt-5.4-nano`, `gpt-5.6-luna`, `gpt-6-luna`, `gpt-oss-120b`, `gpt-oss-20b`. Any other name runs as `gpt-4o-mini`. That includes `gpt-4.1-nano`, Qwen and Llama models, and Amazon Bedrock `claude-3-haiku`. The call gets a non-fatal `calling.error` with `"error": "model_substituted"`, `requested_model`, `substitute_model`, and `"reason": "requested model not in allowed list"` (`post_model_substituted`, `requested_post_model`, `substitute_post_model`, and `"reason": "requested post model not in allowed list"` for the summary model). If no model is available at all, the agent does not start.

OpenAI's announced shutdown dates, after which the model leaves this list: `gpt-5-mini` and `gpt-5-nano` on 2026-12-11, `gpt-4o-mini` and `gpt-4.1-mini` on 2027-01-14, `gpt-5.4-nano` on 2027-04-01. The other OpenAI-served models have no announced date. Each of those models stays on the list until OpenAI shuts it down. The platform default changes before `gpt-4o-mini` shuts down. `gpt-6-luna` has a context window of 1,050,000 tokens.

`model@provider` selects a provider, for example `gpt-6-luna@azure-openai`. The recognized suffixes are `openai`, `azure-openai`, and `anthropic`. Choose a provider that serves that model. An unrecognized suffix, such as `gpt-oss-120b@groq.ai`, runs as `gpt-4o-mini`. Without a suffix, the model is served by whichever of its providers is available, in failover order: OpenAI then Azure OpenAI for the OpenAI-served models, Groq then Together AI for `gpt-oss-120b`, and Groq for `gpt-oss-20b`. A request the provider refuses at its rate limit is sent again at once to the same model on the next provider, and the call's later requests start there while the limit lasts. A request that receives nothing for 10 seconds is cut and sent once more: to the same model on another provider when one serves it, otherwise to the same provider. The rest of that call's requests stay on the provider the retry used. If the caller spoke during the wait, the retry includes their words.

`reasoning_effort` and `verbosity` go on `prompt` or `post_prompt`. They are not read from `params`. `verbosity` is `low` (the default), `medium`, or `high`; any other value uses `low`.

| Models | `reasoning_effort` | Default |
|--------|--------------------|---------|
| `gpt-5.4-mini`, `gpt-5.4-nano`, `gpt-5.6-luna`, `gpt-6-luna` | `none`, `low`, `medium`, `high`, `xhigh` | `none` |
| `gpt-5-mini`, `gpt-5-nano` | `minimal`, `low`, `medium`, `high` | `minimal` |

A `reasoning_effort` value the model does not accept is replaced with that default before the request is sent. Other models ignore both keys. `temperature` and `top_p` apply only when `reasoning_effort` is `none`. `prompt.temperature` and `post_prompt.temperature` are floats from `0.0` to `2.0` (parameter default `1.0`). OpenAI models default `prompt.temperature` to `0.3` and `prompt.top_p` to `0.9`. `presence_penalty` and `frequency_penalty` are not used on the models in the table. `gpt-6-luna` does not use them. With `reasoning_effort` at `none`, it defaults to temperature `0.3` and `top_p` `0.9`.

`params.rescue_model` defaults to `gpt-6-luna`. A turn the agent's model cannot answer goes once to the rescue model, with the same conversation, tools, and step, and the next turn returns to the agent's model. That happens when two replies in one request are discarded as degenerate output, a reply writes a tool call as text twice in one request, the provider refuses calls to a tool the request did not offer more than twice in one caller turn, or the provider refuses the request even when it is sent again without tools. There is no rescue when the agent's model is the rescue model, the name is not a model the platform has configured, the call is not allowed to use it, or for HTTP errors and timeouts. Set `rescue_model` to the agent's own model to turn it off.

### Turn Taking

When the agent decides you have stopped speaking is controlled by `params.turn_detection` and `params.end_of_speech_timeout`. Turn detection is **on by default** (`both`), fusing sentence punctuation with an acoustic model.

If the agent interrupts callers or leaves dead air, that is the knob — see [Turn Taking](ai-agent-turn-taking.md).

### Multi-Language Support

`languages` is a fixed set: each entry has one voice. `code: multi` turns on code-switching mode. Outside that mode, `multi` is an ordinary language code. The agent still answers in that entry's single voice. Answering in the caller's language requires `ai.multilingual`.

```yaml
- ai:
    prompt: "You are a customer service agent."
    languages:
      - name: "English"
        code: "en-US"
        voice: "rime.spore"
        double_turn_fillers: ["One moment."]
```

### Multilingual — switching language mid-call

`languages` configures a **fixed set**. `multilingual` (shipped 2026-08-19) continuously detects the other party's language and switches TTS voice and language when it changes.

**They are mutually exclusive.** Per the docs: *"`multilingual` and `languages` are mutually exclusive. If both are set, SignalWire uses `multilingual` and ignores `languages` entirely."* Setting both does not merge them and does not error — `languages` is simply dropped. This is the first thing people get wrong.

**Recognition hints are not passed in code-switching mode.** One `ai.hints` list covers every language the agent uses; there are no per-language hints. When speech recognition runs in code-switching mode (`multilingual` is set, or a `languages` entry whose `code` is `multi` on a recognizer that code-switches on `multi`), string hints and `hint` values are not passed to speech recognition, and no error is returned. For a `languages` entry, hints are dropped only while that entry is active, and only when `multi` is the first code. `code: ["en-US", "multi"]` keeps hints. Pattern/replace rules still apply to the transcript in every mode. Outside code-switching mode, every engine receives hints, and `multi` is an ordinary language code.

Docs: `/docs/swml/reference/calling/ai/multilingual`

```yaml
ai:
  multilingual:
    start_language: en
    allowed: [en, es, fr]
    languages:
      - language: default          # fallback voice
        voice: elevenlabs.rachel
      - language: es
        voice: elevenlabs.maria
      - language: fr
        voice: gcloud.fr-FR-Neural2-B
```

Note the `language: default` entry — that is the fallback, not a language code.

**Top-level keys:**

| Key | Type | Default |
|-----|------|---------|
| `languages` | object[] | required |
| `allowed` | string[] | — (restricts which languages may be switched to) |
| `engine` | string | `deepgram` |
| `model` | string | `nova-3` |
| `provider` | string | — |
| `start_language` | string | `en` |
| `min_switch_words` | integer | `2` |
| `fillers` | string[] \| object | — |
| `function_fillers` | string[] \| object | — |
| `turn_fillers` | string[] \| object | — |

`engine` and `model` here select the **recognizer**, not the TTS voice — TTS is per-language inside `languages[]`.

**Inside `languages[]`:**

| Field | Type | Notes |
|-------|------|-------|
| `language` | string, required | Language code, or `default` for the fallback |
| `voice` | string | TTS voice spec |
| `model` | string | TTS model |
| `engine` | string | **Deprecated** — put the engine in the `voice` spec instead (`elevenlabs.maria`) |
| `params` | object | Per-voice tuning, e.g. ElevenLabs `stability` and `similarity` |

```json
{ "ai": { "multilingual": {
  "min_switch_words": 1,
  "languages": [
    {"language": "default", "voice": "elevenlabs.josh", "params": {"stability": 0.6, "similarity": 0.8}},
    {"language": "es", "voice": "elevenlabs.maria", "params": {"stability": 0.4, "similarity": 0.9}}
  ]
}}}
```

`min_switch_words` is the hysteresis knob: how many words in the new language before the agent commits to switching. Lower it for snappier switching, raise it if the agent flips language on a stray loanword.

## SWAIG (SignalWire AI Gateway)

SWAIG allows your AI agent to call server-side functions via HTTP POST.

### How SWAIG Works

1. AI decides it needs to call a function (e.g., "check_balance")
2. SignalWire sends HTTP POST to your SWAIG endpoint
3. Your server processes the request and returns JSON
4. AI receives the response and continues the conversation

### SWAIG Request Format

```json
{
  "function": "check_balance",
  "args": {
    "account_number": "12345"
  },
  "meta_data": {
    "call_id": "c1234567-89ab-cdef-0123-456789abcdef",
    "from": "+15559876543",
    "to": "+15551234567"
  }
}
```

### SWAIG Response Format

```json
{
  "response": "The account balance for account 12345 is $1,234.56",
  "action": []
}
```

### SWAIG Endpoint (Python/Flask)

```python
from flask import Flask, request, jsonify

app = Flask(__name__)

@app.route('/swaig', methods=['POST'])
def handle_swaig():
    data = request.json

    function = data.get('function')
    args = data.get('args', {})
    meta = data.get('meta_data', {})

    # Route to appropriate function
    handlers = {
        'check_balance': check_balance,
        'transfer_funds': transfer_funds,
        'get_recent_transactions': get_recent_transactions
    }

    handler = handlers.get(function)
    if not handler:
        return jsonify({
            "response": f"Unknown function: {function}",
            "action": []
        })

    # Call handler
    result = handler(args, meta)

    return jsonify({
        "response": result,
        "action": []
    })

def check_balance(args, meta):
    account_number = args.get('account_number')
    # Database lookup...
    balance = 1234.56  # Example
    return f"The balance for account {account_number} is ${balance:.2f}"

def transfer_funds(args, meta):
    from_account = args.get('from_account')
    to_account = args.get('to_account')
    amount = args.get('amount')
    # Process transfer...
    return f"Transferred ${amount} from {from_account} to {to_account}"

def get_recent_transactions(args, meta):
    account_number = args.get('account_number')
    # Database query...
    return "Your last 3 transactions: $50 on Jan 1, $100 on Jan 5, $25 on Jan 10"

if __name__ == '__main__':
    app.run(port=5000)
```

### SWML with Function Metadata

Help the AI understand available functions by including metadata:

```yaml
version: 1.0.0
sections:
  main:
    - answer: {}
    - ai:
        prompt: "You are a banking assistant. Help customers check balances and transfer funds."
        post_prompt_url: "https://example.com/swaig"
        functions:
          - name: "check_balance"
            purpose: "Check the balance of a customer's account"
            arguments:
              - name: "account_number"
                type: "string"
                description: "The customer's account number"
          - name: "transfer_funds"
            purpose: "Transfer funds between accounts"
            arguments:
              - name: "from_account"
                type: "string"
                description: "Source account number"
              - name: "to_account"
                type: "string"
                description: "Destination account number"
              - name: "amount"
                type: "number"
                description: "Amount to transfer in dollars"
```

**For advanced SWAIG patterns, see: [AI Agent Functions](ai-agent-functions.md)**

## Example: Complete Drive-Thru Agent

Based on the HolyGuacamole example using the Python SDK:

```python
#!/usr/bin/env -S uv run
# /// script
# dependencies = ["signalwire-sdk"]
# ///

from signalwire import AgentBase
from signalwire import FunctionResult

class DriveThruAgent(AgentBase):
    def __init__(self):
        super().__init__(name="drive-thru", port=3000)

        # Configure voice
        self.add_language("English", "en-US", "rime.spore")

        # Set agent personality
        self.prompt_add_section("Role", """
You are a friendly drive-thru order taker for HolyGuacamole.

Process:
1. Greet customer warmly
2. Take their order using add_item function
3. Ask if they want to add anything else
4. Confirm the order
5. Give them the total and estimated time
""")

        # Order state
        self.order = []
        self.menu = {
            'burrito': 8.99,
            'taco': 3.99,
            'chips': 2.99,
            'guacamole': 1.99,
            'soda': 1.99
        }

    @AgentBase.tool(
        name="add_item",
        description="Add an item to the order",
        parameters={
            "item_name": {"type": "string", "description": "Name of the item"},
            "quantity": {"type": "number", "description": "Quantity to order", "required": False},
            "customizations": {"type": "string", "description": "Special requests", "required": False}
        }
    )
    def add_item(self, args, raw_data):
        """Add an item to the order"""
        item_name = args.get("item_name", "").lower()
        quantity = args.get("quantity", 1)
        customizations = args.get("customizations")

        if item_name not in self.menu:
            return FunctionResult(f"Sorry, we don't have {item_name}. Would you like something else?")

        price = self.menu[item_name]
        self.order.append({
            'item': item_name,
            'quantity': quantity,
            'price': price,
            'customizations': customizations
        })

        total = sum(item['price'] * item['quantity'] for item in self.order)

        return FunctionResult(f"Added {quantity} {item_name}. Anything else? Your current total is ${total:.2f}")

    @AgentBase.tool(
        name="confirm_order",
        description="Confirm and finalize the order",
        parameters={}
    )
    def confirm_order(self, args, raw_data):
        """Confirm and finalize the order"""
        if not self.order:
            return FunctionResult("You haven't ordered anything yet. What would you like?")

        items = ", ".join([
            f"{item['quantity']} {item['item']}"
            for item in self.order
        ])

        total = sum(item['price'] * item['quantity'] for item in self.order)

        return FunctionResult(f"Your order: {items}. Total: ${total:.2f}. Please pull forward to the window. Thank you!")

if __name__ == "__main__":
    agent = DriveThruAgent()
    agent.run()
```

**To learn more about building SDK-based agents, see: [AI Agent SDK Basics](ai-agent-sdk-basics.md)**

## AI Billing & Metering

Rates change, so don't quote prices from memory. Get current AI agent pricing from https://signalwire.com/pricing#ai-agents when a cost estimate is needed.

How AI runtime is metered:

- **AI runtime bills the entire time the AI is active on the call** — including while on `ai_hold`. Pausing speech processing does NOT pause the meter.
- **Transfers stop the meter**: with an `execute_swml` function using `"transfer": true`, the AI leaves the call and AI billing stops as soon as the transfer completes.
- **Post-prompt processing is never billed as AI runtime** — it always runs after the AI call ends and never extends AI billing.
- **Each AI leg is metered independently** — two simultaneous AI legs run two meters.
- **Usage rounds UP to the nearest minute** — a 2m20s AI session bills as 3 minutes. Voice legs (inbound and outbound) are billed individually the same way.
- **The TTS voice affects cost** — different TTS voices can carry different charges, and some bill a separate Text to Speech line on top of AI runtime. Set the voice explicitly in `ai.languages` instead of relying on the platform default, which can change. Use the engine-prefixed form `voice: <engine>.<voice>` (optionally `<engine>.<voice>:<model>`). A voice that cannot be resolved is substituted, so a bad voice ID changes both the sound and the cost. Text a voice failed before speaking is not billed. See [Voice Selection](#voice-selection).

### Cost Guardrails

There are **no Space-level spend or duration alerts or caps** — set your own limits on every AI call:

- **answer.max_duration**: Hard ceiling on the call (default 14400 seconds = 4 hours, which is also the **platform maximum** — 14400 is the largest accepted value); disconnects instantly when reached
- **params.hard_stop_time**: Caps the AI session. A bare number is seconds. `"30m"`, `"30:00"`, and `"1800"` are all 30 minutes; `"1h30m"` is 90 minutes. See [Duration values](#duration-values). When the time passes, the AI gives one last reply using `hard_stop_prompt`, then the AI ends and the next SWML instruction runs, so it is not an instant cutoff and does not hang up by itself. Values beyond 4 hours are inert — the platform maximum ends the call first.

Without these, a stuck AI call meters until the 4-hour platform limit ends it.

## Best Practices Quick Reference

### Prompting
- Treat AI like a person, not a program
- Say what the agent should do, not what it must never do; enforce the "never" in code ([Patterns](ai-agent-patterns.md#code-runs-the-agent))
- Avoid over-prompting

**→ Full guide: [AI Agent Prompting](ai-agent-prompting.md)**

### Functions
- Fetch data through SWAIG functions, not the prompt
- Keep sensitive values out of the prompt: see [Gotchas](#gotchas)

**→ Full guide: [AI Agent Functions](ai-agent-functions.md)**

### Deployment
- Start simple, iterate constantly
- Use environment variables for configuration
- Monitor post-prompt data
- Test continuously with real phone calls

**→ Full guide: [AI Agent Deployment](ai-agent-deployment.md)**

## When to Pull Additional Documentation

**Most tasks can be completed using the focused workflow guides above.** Pull additional reference documentation only when you need:

### ✅ DO Pull References When:

**User asks for specific API details:**
- "What are all the parameters for AgentBase constructor?" → [AgentBase API](../reference/sdk/agent-base.md)
- "What actions can FunctionResult return?" → [FunctionResult](../reference/sdk/function-result.md)
- "How do I configure environment variables?" → [Environment Variables](../reference/deployment/environment-variables.md)

**User needs advanced features not shown in examples:**
- Complex workflow with state transitions → [Contexts & Steps](../reference/sdk/contexts-steps.md)
- Pre-built agent templates → [Prefabs](../reference/sdk/prefabs.md)
- Advanced DataMap with array processing → [DataMap Advanced](../reference/sdk/datamap-advanced.md)
- Amazon Bedrock integration → [Bedrock Integration](../reference/sdk/bedrock-agent.md)

**User is deploying to specific platform:**
- AWS Lambda, Google Cloud Functions, Azure → [Serverless Deployment](../reference/deployment/serverless.md)
- WebRTC browser integration → [SignalWire Integration](../reference/deployment/signalwire-integration.md)
- Multi-agent server setup → [AgentServer](../reference/sdk/agent-server.md)

**User is debugging production issues:**
- Real-time monitoring needs → [AI Agent Debug Webhooks](ai-agent-debug-webhooks.md)
- Testing strategies → [AI Agent Testing](ai-agent-testing.md)
- Security hardening → [AI Agent Security](ai-agent-security.md)

### ❌ DON'T Pull References When:

**User wants basic examples:**
- "How do I create a simple AI agent?" → Use examples in the workflow guides
- "How do I add a SWAIG function?" → See [AI Agent SDK Basics](ai-agent-sdk-basics.md) or this page
- "What's the best way to prompt?" → See [AI Agent Prompting](ai-agent-prompting.md)

**User asks general "how do I" questions:**
- "How do I handle transfers?" → See [AI Agent Functions](ai-agent-functions.md)
- "How do I add voice configuration?" → See [AI Agent SDK Basics](ai-agent-sdk-basics.md)
- "How do I test my agent?" → See [AI Agent SDK Basics](ai-agent-sdk-basics.md)

**You can answer from the workflow guides:**
- If the pattern exists in the focused workflow files
- If the best practice is covered in [AI Agent Prompting](ai-agent-prompting.md)
- If the deployment pattern is in [AI Agent Deployment](ai-agent-deployment.md)

### Quick Reference Map

**When building basic agents:**
- This file + [AI Agent SDK Basics](ai-agent-sdk-basics.md) + [AI Agent Prompting](ai-agent-prompting.md)

**When deploying to production:**
- This file + [AI Agent Deployment](ai-agent-deployment.md) + [AI Agent Error Handling](ai-agent-error-handling.md) + [AI Agent Security](ai-agent-security.md)

**When deploying serverless:**
- This file + [AI Agent Deployment](ai-agent-deployment.md) + [Serverless Deployment](../reference/deployment/serverless.md)

**When building complex workflows:**
- This file + [AI Agent Functions](ai-agent-functions.md) + [Contexts & Steps](../reference/sdk/contexts-steps.md)

**When user needs complete API reference:**
- [AgentBase API](../reference/sdk/agent-base.md) for constructor/method details
- [FunctionResult](../reference/sdk/function-result.md) for action catalog
- [Skills System](../reference/sdk/skills-complete.md) for built-in skills reference

**When looking for working code examples:**
- [Working Examples](../reference/examples/) directory has 6 complete implementations

## Gotchas

- **Name the engine in every voice string.** The default voice, and the engine a bare voice name resolves against, have both changed. See [Voice Selection](#voice-selection).
- **Keep sensitive values in `meta_data`.** Values a function stores with `set_meta_data` are sent only to functions that share its `meta_data_token`. `global_data` is sent with every function request and can be expanded into the prompt, so keep secrets out of it and out of the prompt.

## Next Steps

**Choose your path:**

1. **Simple SWML AI** - Continue with this page, add SWAIG functions as needed
2. **Python SDK** - Go to [AI Agent SDK Basics](ai-agent-sdk-basics.md)
3. **Production Deployment** - See [AI Agent Deployment](ai-agent-deployment.md)
4. **Learn Prompting** - Read [AI Agent Prompting](ai-agent-prompting.md)
5. **Build Functions** - Explore [AI Agent Functions](ai-agent-functions.md)

**Other related workflows:**
- [Fabric & Relay](fabric-relay.md) - Real-time agent control
- [Webhooks & Events](webhooks-events.md) - Track AI interactions and debugging
- [Call Control](call-control.md) - Integrate AI with call features
