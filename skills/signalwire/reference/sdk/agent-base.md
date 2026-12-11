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
    parameters: dict,
    handler: Callable,
    secure: bool = True,
    fillers: dict[str, list[str]] = None,
    webhook_url: str = None,
    required: list[str] = None,
    vouched: bool = False,
    nullable_optional: bool = None,
    middleware = None,
    needs_conversation: bool = False,
    **swaig_fields
) -> 'AgentBase'
```

**Parameters:**
- `name` - Function identifier. Unique on the agent
- `description` - What the function does. The model reads this to decide when to call it
- `parameters` - JSON Schema for the arguments
- `handler` - `(args, raw_data) -> FunctionResult`. It may be an `async def`. `raw_data` is the SWAIG request. `tool_call_id` identifies the model's tool call, is the same when the platform sends that request again, and is absent from requests the platform makes on its own, such as `startup_hook`
- `secure` - Require token validation. Default `True`
- `fillers` - Per-language phrases to say while processing, `{"en-US": ["..."]}`
- `webhook_url` - Forward the call to this URL instead of the local handler
- `required` - Required parameter names from the schema
- `vouched` - Default `False`. `True` when the arguments must come from the caller, not from the model's guesses. The tool gains a required boolean `data_supplied_by_user` ("True only if the user gave these details themselves in this call."). Unless the model sends `true`, the handler does not run. The model gets "`<name>` was not run." and the tool prompt "Get the answer from the user before using this tool." The handler never sees the argument
- `nullable_optional` - `True` lets the model send `null` for each argument that isn't required. A `null` reaches the handler as an argument that wasn't given. `None` follows `set_nullable_optional_parameters()`
- `middleware` - Middleware for this tool's calls only, inside the agent-wide middleware from `add_tool_middleware()`
- `needs_conversation` - Default `False`. `True` when the handler reads the conversation. Rendering the SWML turns on `swaig_post_conversation`, so every tool request carries the call log, unless that parameter was set to `False`
- `**swaig_fields` - Other SWAIG fields, such as `wait_file` and `wait_file_loops`

`define_tool()` always sets the agent's webhook URL. To describe a function the platform implements itself, use `define_native_tool()`.

**What the model reads as the outcome:**

- A `FunctionResult`, or a dict with a `response` or an `action`, is sent as it is
- Any other dict reaches the model as JSON. An empty dict tells the model the outcome is unknown
- `None` sends "Function executed successfully"
- Raising `ToolRefusal(tool_result, tool_prompt)` declines the call. `tool_result` is what is true now. `tool_prompt` is what to do next. Import it from `signalwire`
- Any other exception is logged, not sent. The model is told the function failed before it finished, so whether it took effect is unknown, and not to tell the caller it worked or that it didn't

A transport retry (same `call_id`, `tool_call_id`, and function name, after a timeout, a failed connection, or a 5xx) is answered with the first attempt's result. A retry that arrives while the first attempt is still running waits for it. This is on by default. `set_tool_resend_dedupe(False)` runs every request. The record stays in the process, so a retry that reaches another replica runs the tool again. A call the model makes again has a new `tool_call_id` and runs. A request with no `tool_call_id` always runs. A handler that raises is answered with the failed-before-it-finished result, and a retry gets that result. An exception raised in middleware, including `ToolRefusal`, is not kept, so a retry runs the call again.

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
    description: str = None,    # Defaults to the docstring, else "Function {name}"
    parameters: dict = None,    # JSON Schema. Omitted: inferred from type hints
    secure: bool = True,
    fillers: dict[str, list[str]] = None,
    webhook_url: str = None,
    required: list[str] = None,
    vouched: bool = False,
    nullable_optional: bool = None,
    middleware = None,
    needs_conversation: bool = False
)
```

The decorator takes the same `vouched`, `nullable_optional`, `middleware`, and `needs_conversation` arguments as `define_tool()`. When `parameters` is omitted, the JSON Schema is inferred from type hints.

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

### define_native_tool()

Describe a function the platform implements itself, such as `check_time`, in your own words. It is sent with `web_hook_url: "native"`. No webhook is called. The platform's implementation reads its own fixed argument names, so `parameters` only tells the model what to send and must use those names. `None` sends an empty object schema. `end_call` is native only on realtime models. On other agents, end the call from a tool with a `hangup` action.

```python
agent.define_native_tool("check_time", "Tell the caller the current time when they ask.")
```

`set_native_functions()` turns on the platform's built-in functions without your own description.

### add_tool_middleware()

Run a function around every `define_tool()` call, after middleware added before it. It does not cover DataMap or native tools, which run on the platform. Called as `middleware(name, args, raw_data, call_next)`. Call `call_next(args, raw_data)` to run the rest of the chain and the handler, possibly with changed arguments. What middleware returns is the result. Raising `ToolRefusal` declines the call. Any other exception gives the model the unknown-outcome result. Agent-wide middleware runs outside a tool's own `middleware=`. For an `async def` handler, `call_next` returns an awaitable. The retry dedupe runs first, before any middleware. Synchronous handlers for different calls run at once in worker threads, so guard shared state.

### set_nullable_optional_parameters()

`set_nullable_optional_parameters(True)` lets every tool's optional arguments take `null` as well as their type, which strict schemas require. A `null` reaches the handler as an argument that wasn't given. Applied when the SWML is rendered, so it covers tools defined before or after the call. A tool's own `nullable_optional` overrides it.

### set_unavailable_function_response()

Set the text the model gets when it calls a tool it can't use right now, such as one the current step's function list doesn't offer, or one the agent doesn't have. Without it, the platform says nothing ran, which steps offer the tool, and which tools are available now. The text can use `${function}`, `${tools}` (comma-separated tools the request offered), and `${steps}` (the current context's other steps whose functions include the tool; empty for a name the agent doesn't have). Empty text raises `ValueError`.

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

### on_call_start()

Runs when the call starts, before the AI's first turn. This registers the platform's `startup_hook`, which the platform calls once after the call is answered and never offers to the model. The platform waits for it, so keep handlers short. Usable as a decorator or called directly. Handlers run in registration order. The handler is `handler(raw_data)` and returns a `FunctionResult` or `None`.

Actions from every handler run at once, in registration order. Response text is added to the conversation as a system message the model reads before it speaks. Several handlers' texts are joined, one per line. Only a plain string response is used. Realtime models run the actions and drop the text. An exception is logged and that handler's result is dropped, so one failure does not stop the call or the other handlers.

```python
@agent.on_call_start
def load_caller(raw_data):
    return (FunctionResult("The caller is a gold member.")
            .update_global_data({"tier": "gold"}))
```

### on_ai_event()

Register a handler for AI events the platform posts during the call, such as `ai.speech_detect` for each final of the caller's speech, with its `text` and the recognizer's `words` and confidences. Called as `handler(event_type, params, event)`. The return value is ignored. An exception is logged. It may be sync or async.

The agent sets `event_webhook_url` to its own `/ai_events` endpoint. If you set `event_webhook_url` yourself, events go there instead, and the agent logs `event_webhook_url_already_set`. The endpoint takes POST under the agent's basic auth, and checks the signature when a signing key is set. It needs the agent's own web server, so it is not available in serverless modes. A call with `redact_prompt` set sends no `ai.speech_detect` events unless debug is on.

`record_speech_finals()` keeps those finals for tool handlers. `speech_finals(call_id)` returns them oldest first, each `{"text", "words", "timestamp"}`. `words` is `[{"word", "confidence"}]`, as the recognizer heard them, before hints and number formatting change the text. `since` limits to finals from that epoch time on. The list is empty when recording is off or the call has no finals. Defaults keep 200 finals per call and 500 calls. Same webhook and serverless limits as `on_ai_event()`.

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
