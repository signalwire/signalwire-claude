# AgentBase Reference

Complete reference for the `AgentBase` class - the foundation for all SignalWire AI Agents.

## Import

```python
from signalwire import AgentBase
```

## Class Definition

```python
class AgentBase(
    AuthMixin,
    WebMixin,
    SWMLService,
    PromptMixin,
    ToolMixin,
    SkillMixin,
    AIConfigMixin,
    ServerlessMixin,
    StateMixin
)
```

## Constructor Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `name` | str | **required** | Agent identifier, used in logs and URLs |
| `route` | str | `"/"` | HTTP endpoint path for this agent |
| `host` | str | `"0.0.0.0"` | Host address to bind server |
| `port` | int | `3000` | Port number for HTTP server |
| `basic_auth` | tuple | `None` | `(username, password)` for HTTP basic auth. Leave `basic_auth` and `SWML_BASIC_AUTH_PASSWORD` unset and the SDK generates a random password each startup and keeps it in memory. The startup log names the username and marks the credentials as generated. It does not include the password. A generated pair uses `SWML_BASIC_AUTH_USER` when set, otherwise `signalwire` in Python and the agent's `name` in TypeScript. With only `SWML_BASIC_AUTH_PASSWORD` set, both SDKs use `signalwire`. A restart then fails the next function call and the post-prompt summary on calls already in progress. Set a fixed pair in production. |
| `signing_key` | str | `None` | Project signing key. TypeScript: `signingKey`. Or set `SIGNALWIRE_SIGNING_KEY`. With a key, unsigned or mis-signed POSTs to the SWML, SWAIG, and post-prompt endpoints get 403. Without one, the agent logs a startup warning and accepts unsigned requests. |
| `use_pom` | bool | `True` | Enable Prompt Object Model for structured prompts |
| `swaig_secret` | str | `None` | Secret for function tokens (the `__token` query parameter on a secure function `web_hook_url`) and the post-prompt token. TypeScript: `swaigSecret`. Or set `SIGNALWIRE_SWAIG_SECRET`. Without a fixed secret, each process generates its own and tokens break across restarts and replicas. |
| `token_expiry_secs` | int | `3600` | Token lifetime in seconds. TypeScript: `tokenExpirySecs`. One hour by default; set it longer than your longest call. |
| `auto_answer` | bool | `True` | Automatically answer incoming calls |
| `record_call` | bool | `False` | Enable call recording |
| `record_format` | str | `"mp4"` | Recording format (mp4, wav, mp3) |
| `record_stereo` | bool | `True` | Record in stereo (separate channels) |
| `default_webhook_url` | str | `None` | Default URL for SWAIG function webhooks |
| `agent_id` | str | `None` | Custom agent ID (auto-generated if not provided) |
| `native_functions` | list | `None` | List of native SWML functions to expose |
| `suppress_logs` | bool | `False` | Disable structured logging output |

## Prompt Methods (from PromptMixin)

### prompt_add_section()

Add a section to the prompt.

```python
def prompt_add_section(
    self,
    title: str,
    body: str = None,
    bullets: List[str] = None
) -> 'AgentBase'
```

**Parameters:**
- `title` - Section header name
- `body` - Paragraph text content
- `bullets` - List of bullet points

**Returns:** Self for method chaining

**Examples:**

```python
# Simple text section
agent.prompt_add_section("Role", "You are a helpful assistant.")

# Section with bullets
agent.prompt_add_section(
    "Guidelines",
    body="Follow these rules:",
    bullets=["Be concise", "Be helpful", "Be accurate"]
)

# Bullets only
agent.prompt_add_section("Tasks", bullets=["Answer questions", "Provide support"])
```

### prompt_add_subsection()

Add a subsection under an existing section.

```python
def prompt_add_subsection(
    self,
    section_title: str,
    subsection_title: str,
    body: str = None,
    bullets: List[str] = None
) -> 'AgentBase'
```

### set_post_prompt()

Set the post-prompt for conversation summarization.

```python
def set_post_prompt(
    self,
    text: str = None,
    json_schema: dict = None
) -> 'AgentBase'
```

**Examples:**

```python
# Text summary
agent.set_post_prompt("Summarize this conversation in 2-3 sentences.")

# Structured JSON output
agent.set_post_prompt(json_schema={
    "type": "object",
    "properties": {
        "resolved": {"type": "boolean"},
        "category": {"type": "string"},
        "summary": {"type": "string"}
    }
})
```

### get_prompt()

Get the current prompt content.

```python
def get_prompt(self) -> Union[str, List[dict]]
```

### get_post_prompt()

Get the current post-prompt content.

```python
def get_post_prompt(self) -> Optional[str]
```

## Tool Methods (from ToolMixin)

### define_tool()

Programmatically define a SWAIG function.

```python
def define_tool(
    self,
    name: str,
    description: str,
    handler: Callable,
    parameters: dict = None,
    secure: bool = False,
    fillers: dict[str, list[str]] = None,
    wait_file: str = None,
    wait_file_loops: int | str = None
) -> 'AgentBase'
```

**Parameters:**
- `name` - Function identifier
- `description` - Description for AI to understand when to call
- `handler` - Callable with signature `(args, raw_data) -> FunctionResult`
- `parameters` - JSON Schema for function parameters
- `secure` - Require token validation
- `fillers` - Per-language phrases to say while processing, `{"en-US": ["..."]}`
- `wait_file` - Audio URL to play while the function runs. Plays once unless `wait_file_loops` says otherwise, and stops when the function returns. If a filler is still playing then and the file hasn't ended, the file keeps playing under it until the filler finishes or the agent starts its reply
- `wait_file_loops` - How many more times to replay `wait_file` after it first finishes. Omitted or `0` plays once. `-1` or `"endless"` replays until the function returns

**Example:**

```python
self.define_tool(
    name="get_balance",
    description="Get the account balance for a customer",
    parameters={
        "account_id": {
            "type": "string",
            "description": "Customer account ID"
        }
    },
    handler=self.handle_get_balance,
    fillers={"en-US": ["Let me check that for you", "One moment please"]}
)
```

### @AgentBase.tool Decorator

Declarative function definition.

```python
@AgentBase.tool(
    name: str = None,           # Defaults to method name
    description: str = None,    # Required
    parameters: dict = None,    # JSON Schema
    secure: bool = False,
    fillers: dict[str, list[str]] = None,
    wait_file: str = None,
    wait_file_loops: int | str = None
)
```

**Example:**

```python
@AgentBase.tool(
    name="transfer_call",
    description="Transfer the call to a support agent",
    parameters={
        "department": {
            "type": "string",
            "description": "Department to transfer to",
            "enum": ["sales", "support", "billing"]
        }
    }
)
def transfer_call(self, args, raw_data):
    dept = args.get("department")
    return FunctionResult(f"Transferring to {dept}").add_action(
        "transfer", {"dest": f"sip:{dept}@company.com"}
    )
```

### register_swaig_function()

Register a pre-built SWAIG function dictionary.

```python
def register_swaig_function(self, func_dict: dict) -> 'AgentBase'
```

Used primarily with DataMap:

```python
datamap = DataMap("search").purpose("Search").webhook("GET", url)
agent.register_swaig_function(datamap.to_swaig_function())
```

## Skill Methods (from SkillMixin)

### add_skill()

Add a skill to the agent.

```python
def add_skill(
    self,
    skill_name: str,
    params: dict = None
) -> 'AgentBase'
```

**Example:**

```python
agent.add_skill("web_search", {
    "api_key": os.environ["GOOGLE_API_KEY"],
    "search_engine_id": os.environ["GOOGLE_CSE_ID"]
})

agent.add_skill("datetime", {"timezone": "America/Chicago"})
```

### remove_skill()

Remove a skill from the agent.

```python
def remove_skill(self, skill_name: str) -> bool
```

### has_skill()

Check if a skill is loaded.

```python
def has_skill(self, skill_name: str) -> bool
```

### list_skills()

Get list of loaded skill names.

```python
def list_skills(self) -> List[str]
```

## AI Configuration Methods (from AIConfigMixin)

### add_language()

Add a language with voice configuration.

```python
def add_language(
    self,
    name: str,
    code: str,
    voice: str,
    speech_fillers: List[str] = None,
    function_fillers: List[str] = None
) -> 'AgentBase'
```

**Parameters:**
- `name` - Human-readable language name
- `code` - Language code (e.g., "en-US", "es-MX")
- `voice` - TTS voice identifier
- `speech_fillers` - Phrases during speech processing
- `function_fillers` - Phrases during function execution

**Example:**

```python
agent.add_language(
    "English",
    "en-US",
    "rime.spore",
    speech_fillers=["um", "let me think"],
    function_fillers=["one moment", "checking"]
)
```

### set_multilingual()

```python
def set_multilingual(self, config: dict[str, Any]) -> 'AgentBase'
```

TypeScript: `setMultilingual(config: Record<string, unknown>): this`

### add_hints()

Add speech recognition hints.

When speech recognition runs in code-switching mode (`set_multilingual()` / `setMultilingual()`, or a `languages` entry whose `code` is `multi` on a recognizer that code-switches on `multi`), string hints and `hint` values are not passed to speech recognition, and no error is returned. That covers `add_hint()`/`addHint()`, `add_hints()`/`addHints()`, and string or `hint` values from `FunctionResult.add_dynamic_hints()`/`addDynamicHints()`. For a `languages` entry, hints are dropped only while that entry is active, and only when `multi` is the first code. `code: ["en-US", "multi"]` keeps hints. Outside code-switching mode, every engine receives hints. `add_pattern_hint()`/`addPatternHint()` still emits a `hint` field; that field is dropped in this mode, and only its `pattern` and `replace` apply.

```python
def add_hints(self, hints: List[str]) -> 'AgentBase'
```

**Example:**

```python
agent.add_hints(["SignalWire", "SWML", "SWAIG", "API", "SDK"])
agent.add_hints(["account number", "routing number"])
```

### set_params()

Set AI behavior parameters.

```python
def set_params(self, params: dict) -> 'AgentBase'
```

**Common Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `end_of_speech_timeout` | int | 700 | ms of audio silence to end turn — see [turn taking](../../workflows/ai-agent-turn-taking.md) |
| `enable_turn_detection` | str \| bool | `both` | `both`, `punct_only`, `acoustic_only`, `off`. `true` is `both`; `false` is `off`. Also accepted as `turn_detection` |
| `attention_timeout` | int | 5000 | ms before attention prompt. `0` disables; otherwise `1000`–`600000`. A nonzero value below `end_of_speech_timeout` is raised to that plus 1000 ms |
| `inactivity_timeout` | int | 600000 | ms before disconnect |
| `barge_match_string` | str | None | Regex for interruption triggers. Setting it turns `transparent_barge` off, even when that param is `true` |
| `barge_min_words` | int | 0 | Words required before barge. `0` turns the count off. Allowed `0` or `1`–`99`; any other value is ignored |
| `ai_volume` | int | 0 | Volume adjustment (-50 to 50 dB) |
| `local_tz` | str | None | Timezone for datetime |
| `energy_threshold` | float | 0.05 | Speech detection sensitivity |
| `stt_engine` | str | None | Speech-to-text engine |

**Example:**

```python
agent.set_params({
    "end_of_speech_timeout": 1000,
    "attention_timeout": 15000,
    "inactivity_timeout": 300000,
    "barge_match_string": "stop|cancel|help|agent",
    "barge_min_words": 2,
    "local_tz": "America/New_York"
})
```

### set_global_data()

Set data available to the AI throughout the conversation.

```python
def set_global_data(self, data: dict) -> 'AgentBase'
```

**Example:**

```python
agent.set_global_data({
    "company_name": "Acme Corp",
    "support_hours": "9am-5pm EST",
    "support_email": "help@acme.com"
})
```

### add_pronounce()

Add pronunciation rules.

```python
def add_pronounce(
    self,
    pattern: str,
    replacement: str,
    ignore_case: bool = True
) -> 'AgentBase'
```

**Example:**

```python
agent.add_pronounce("API", "A P I")
agent.add_pronounce("SQL", "sequel")
agent.add_pronounce("GIF", "jiff")
```

## Call Flow Methods

### add_pre_answer_verb()

Add a verb to execute before answering the call.

```python
def add_pre_answer_verb(
    self,
    verb_name: str,
    config: dict
) -> 'AgentBase'
```

**Pre-answer safe verbs:** transfer, execute, return, label, goto, request, switch, cond, if, eval, set, unset, hangup, send_sms, sleep

**Note:** `play` and `connect` verbs require `"auto_answer": False` in config.

**Example:**

```python
# Play ringback tone
agent.add_pre_answer_verb("play", {
    "urls": ["ring:us"],
    "auto_answer": False
})
```

### add_post_answer_verb()

Add a verb to execute after answering but before the AI starts.

```python
def add_post_answer_verb(
    self,
    verb_name: str,
    config: dict
) -> 'AgentBase'
```

**Example:**

```python
agent.add_post_answer_verb("play", {
    "url": "say:Thank you for calling. This call may be recorded."
})
agent.add_post_answer_verb("sleep", {"time": 500})
```

### add_post_ai_verb()

Add a verb to execute after the AI conversation ends.

```python
def add_post_ai_verb(
    self,
    verb_name: str,
    config: dict
) -> 'AgentBase'
```

**Example:**

```python
agent.add_post_ai_verb("request", {
    "url": "https://api.example.com/call-complete",
    "method": "POST"
})
agent.add_post_ai_verb("hangup", {})
```

### add_answer_verb()

Configure the answer verb.

```python
def add_answer_verb(self, config: dict = None) -> 'AgentBase'
```

**Example:**

```python
agent.add_answer_verb({"max_duration": 3600})  # 1 hour max
```

### clear_*_verbs()

Remove verbs from insertion points.

```python
agent.clear_pre_answer_verbs()
agent.clear_post_answer_verbs()
agent.clear_post_ai_verbs()
```

## Lifecycle Hooks

### on_swml_request()

Called before SWML is generated for each request.

```python
def on_swml_request(
    self,
    request_data: dict = None,
    callback_path: str = None,
    request = None
) -> None
```

**Example:**

```python
def on_swml_request(self, request_data=None, callback_path=None, request=None):
    call_data = (request_data or {}).get("call", {})
    caller = call_data.get("from", "")

    if caller in self.vip_numbers:
        self.prompt_add_section("VIP", "This is a VIP customer.")
```

In TypeScript, `onSwmlRequest` and `renderSwml` merge `global_data` keys into the agent's global data, replacing the value at each key. Other keys override AI config fields. Read the caller from `call.from` (`call.call_id` is the call id).

### on_summary()

Called when a post-prompt summary is received.

```python
def on_summary(
    self,
    summary: dict = None,
    raw_data: dict = None
) -> None
```

**Example:**

```python
def on_summary(self, summary=None, raw_data=None):
    if summary:
        # Log or store the conversation summary
        print(f"Call summary: {summary}")
```

## Server Methods

### run()

Start the HTTP server.

```python
def run(self) -> None
```

### get_full_url()

Get the full URL for this agent's endpoint.

```python
def get_full_url(self, include_auth: bool = False) -> str
```

## Class Attributes

### PROMPT_SECTIONS

Declarative prompt definition.

```python
class MyAgent(AgentBase):
    PROMPT_SECTIONS = {
        "Role": "You are a helpful assistant.",
        "Guidelines": ["Be concise", "Be accurate"],
        "Personality": {
            "body": "You are friendly.",
            "bullets": ["Use casual language"]
        }
    }
```

## Complete Example

```python
#!/usr/bin/env python3
from signalwire import AgentBase
from signalwire import FunctionResult


class CustomerServiceAgent(AgentBase):
    """A complete customer service agent example."""

    def __init__(self):
        super().__init__(
            name="customer-service",
            route="/support",
            port=3000,
            auto_answer=True,
            record_call=True,
            record_stereo=True
        )

        # Configure voice
        self.add_language("English", "en-US", "rime.spore")

        # Build prompt
        self.prompt_add_section(
            "Role",
            "You are a friendly customer service agent for Acme Corp."
        )
        self.prompt_add_section(
            "Guidelines",
            bullets=[
                "Be helpful and professional",
                "Keep responses concise",
                "Use the lookup_order function for order inquiries",
                "Transfer to a human if you cannot help"
            ]
        )

        # Set global context
        self.set_global_data({
            "company": "Acme Corp",
            "hours": "9am-5pm EST"
        })

        # Configure AI behavior
        self.set_params({
            "end_of_speech_timeout": 1000,
            "attention_timeout": 15000,
            "barge_match_string": "agent|human|representative"
        })

        # Add recognition hints
        self.add_hints(["Acme", "order number", "tracking"])

        # Post-call summary
        self.set_post_prompt(json_schema={
            "type": "object",
            "properties": {
                "resolved": {"type": "boolean"},
                "category": {"type": "string"},
                "summary": {"type": "string"}
            }
        })

    @AgentBase.tool(
        name="lookup_order",
        description="Look up an order by order number",
        parameters={
            "order_number": {
                "type": "string",
                "description": "The order number to look up"
            }
        },
        fillers={"en-US": ["Let me look that up", "One moment please"]}
    )
    def lookup_order(self, args, raw_data):
        order_num = args.get("order_number")
        # In real implementation, query database
        return FunctionResult(
            f"Order {order_num} was shipped on Monday and should arrive by Friday."
        )

    @AgentBase.tool(
        name="transfer_to_human",
        description="Transfer the call to a human agent",
        parameters={}
    )
    def transfer_to_human(self, args, raw_data):
        return (FunctionResult("I'll transfer you to a support specialist.")
                .add_action("transfer", {"dest": "sip:support@acme.com"}))

    def on_summary(self, summary=None, raw_data=None):
        if summary:
            print(f"Call completed: {summary}")


if __name__ == "__main__":
    agent = CustomerServiceAgent()
    agent.run()
```
