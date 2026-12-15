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
- **voice**: `<engine>.<voice>[:model]` when neither `languages` nor `multilingual` is set. See [Voice Selection](#voice-selection)
- **params.double_turns**: `false` by default. A planning model (`double_turn_model` if set, otherwise `utility_model`, otherwise `ai_model`) reviews the turn before each reply. Cover the wait with `languages[].double_turn_fillers`
- **params.double_turn_model**: the model for that plan. No effect unless `double_turns` is true. An unrecognized name skips the plan, and the agent replies without one
- **params.visual_input**: How many of the caller's newest video frames `get_visual_input` sends (`true` = 1, or 1–5). Default `1`
- **params.video_blank_image**: HTTPS or HTTP URL of a PNG shown on a video call that has no avatar clips
- **params.barge_functions**: `false` by default. When `false`, functions are not executed while the user is speaking
- **params.tts_number_format**: how the agent speaks phone numbers. `e164` (default, `+12345678901`), `international` (`+1 234-567-8901`), `national` (`(234) 567-8901`), or `generic` (`234 567 8901`). An unrecognized value is ignored and `e164` is used
- **params.attention_timeout**: ms before the attention prompt. `0` disables; otherwise `1000`–`600000`. Default `5000`. A nonzero value below `end_of_speech_timeout` is raised to that timeout plus 1000 ms
- **params.digit_timeout**: ms at the end of digit input. `1`–`29999`; any other value keeps the default `3000`
- **params.hard_stop_time**: Max time the agent stays active, as `HH:MM:SS`, `MM:SS`, or a whole number of seconds. Unit suffixes such as `30m` are not converted (`30m` is 30 seconds)

These parameters are accepted and have no effect: `max_emotion`, `speech_timeout`, `verbose_logs`, `inner_dialog_synced`, `max_response_tokens`, `prompt.confidence`, `post_prompt.confidence`. `params.languages_enabled` also has no effect: `languages` and `multilingual` turn on because they are set, and `false` does not turn either off.

### Voice Selection

Voice specs take the form `<engine>.<voice>[:model]` — for example `elevenlabs.mark:eleven_turbo_v2_5`. The engine part is what keeps your agent's voice stable. A voice that cannot be resolved is substituted and reported once per call as a `relay_script_voice_unresolved` warning (`calling.script.warning`); the document keeps running. If the substitute voice also fails, the AI session ends.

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
      ai_model: gpt-4.1
      utility_model: gpt-4.1-mini    # background work runs here instead
```

The docs recommend a small fast model — `gpt-4o-mini`, `gpt-4.1-mini`, or `gpt-4.1-nano` — because these tasks run on the caller's clock.

**A typo here is invisible.** An unrecognized model name is silently ignored and the main model is used instead. No error is raised, nothing appears in your logs, and the only symptom is that the latency win you expected never materializes. Copy the model name; do not type it from memory.

### Turn Taking

When the agent decides you have stopped speaking is controlled by `params.turn_detection` and `params.end_of_speech_timeout`. Turn detection is **on by default** (`both`), fusing sentence punctuation with an acoustic model.

If the agent interrupts callers or leaves dead air, that is the knob — see [Turn Taking](ai-agent-turn-taking.md).

### Multi-Language Support

`languages` is a fixed set: each entry has one voice. The agent opens in the first entry's language and is told to switch to another listed language only when the caller asks; the switch is the model's decision and is not enforced. When it switches, the voice and the speech recognition language change with that entry.

`code: multi` turns on code-switching recognition for that entry. The agent still answers in that entry's single voice and does not move to another entry, so use it as the only `languages` entry. Outside that mode, `multi` is an ordinary language code. Answering in the language of each turn requires `ai.multilingual`.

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

Speech recognition reports the language of each caller turn. On a change, the model is told the new language and the voice switches to that language's entry. The prompt does not need to name languages.

With the default recognizer, detection covers more languages than `en`, `es`, `fr`, `de`, `hi`, `ru`, `pt`, `ja`, `it`, and `nl`; the SignalWire docs don't list the full set. Multilingual mode does not start, and the agent speaks a single English voice, when a code in `allowed` or `languages` is one the recognizer does not support, or when the `default` entry has no voice (with no `default` entry, the first listed language is checked instead).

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

Note the `language: default` entry — that is the fallback, not a language code. It is the voice the call opens with and the voice for any detected language without its own entry. A single `default` entry keeps that voice for every language.

**Top-level keys:**

| Key | Type | Default |
|-----|------|---------|
| `languages` | object[] | required |
| `allowed` | string[] | omit: any language the recognizer detects |
| `engine` | string | `deepgram` |
| `model` | string | `nova-3` |
| `provider` | string | — |
| `start_language` | string | `en` |
| `min_switch_words` | integer | `2` |
| `fillers` | string[] \| object | — |
| `function_fillers` | string[] \| object | — |
| `turn_fillers` | string[] \| object | — |

`engine` and `model` here select the **recognizer**, not the TTS voice — TTS is per-language inside `languages[]`.

Omit `allowed` to follow any language the recognizer detects. Speech outside that list is still transcribed and answered; the agent keeps its current language. `start_language` is the spoken language before the caller talks. The opening voice is the `default` entry, so give that entry the voice for `start_language`.

**Inside `languages[]`:**

| Field | Type | Notes |
|-------|------|-------|
| `language` | string, required | Language code, or `default` for the fallback |
| `voice` | string | TTS voice spec. Optional; an entry that omits it uses the `default` voice |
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

`min_switch_words` (default `2`) is how many words a turn needs before the language can switch. A value below `1` is treated as `2`. A turn the recognizer is not confident about does not switch, however long it is.

On `multilingual`, a plain array for `fillers` or `function_fillers` is treated as `auto`: those phrases are translated into a language that has no entry of its own. An object is spoken verbatim per language code, and an `auto` key in it is translated the same way. That translation is done the first time a language needs it and reused for the rest of the call. Language-keyed filler maps, including a SWAIG function's `fillers`, resolve the current language, then `auto`, then `default`, with or without `multilingual`. Under `languages`, the current language is the active entry's `code`. `auto` is not translated when that code is `multi`. `turn_fillers` are never translated.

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
- **The TTS voice affects cost** — different TTS voices can carry different charges, and some bill a separate Text to Speech line on top of AI runtime. Set the voice explicitly in `ai.languages` instead of relying on the platform default, which can change. Use the engine-prefixed form `voice: <engine>.<voice>` (optionally `<engine>.<voice>:<model>`). If the voice can't be resolved — a missing engine prefix or a mistyped name — the platform falls back to the default voice and the call continues, so a bad voice ID silently changes both the sound and the cost.

### Cost Guardrails

There are **no Space-level spend or duration alerts or caps** — set your own limits on every AI call:

- **answer.max_duration**: Hard ceiling on the call (default 14400 seconds = 4 hours, which is also the **platform maximum** — 14400 is the largest accepted value); disconnects instantly when reached
- **params.hard_stop_time**: Caps the AI session. Use `HH:MM:SS`, `MM:SS`, or a whole number of seconds (`"30:00"` and `"1800"` are both 30 minutes). Unit suffixes are not parsed: `30m` is read as 30 seconds. When the time passes, the AI gives one last reply using `hard_stop_prompt`, then the AI ends and the next SWML instruction runs, so it is not an instant cutoff and does not hang up by itself. Values beyond 4 hours are inert — the platform maximum ends the call first.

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
