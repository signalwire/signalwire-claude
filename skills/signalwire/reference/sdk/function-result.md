# FunctionResult Reference

`FunctionResult` is the return type for all SWAIG function handlers. It encapsulates the response text and any actions to execute.

## Import

```python
from signalwire import FunctionResult
```

## Constructor

```python
FunctionResult(
    response: str = None,
    post_process: bool = False
)
```

**Parameters:**
- `response` - A prompt injected into the model's context. Write it as an instruction ("Tell the caller..."). The model decides what to say; it is not spoken verbatim. Use the `say` action for exact words.
- `post_process` - If `True`, AI responds before actions execute; if `False`, actions execute immediately

## Basic Usage

### Simple Response

```python
return FunctionResult("Tell the caller the weather in Seattle is 65°F and cloudy.")
```

### Response with Action

```python
return FunctionResult("I'll transfer you now.").add_action(
    "transfer", {"dest": "tel:+15551234567"}
)
```

### Multiple Actions

```python
return (FunctionResult("Let me set that up for you.")
    .add_action("set_global_data", {"customer_verified": True})
    .add_action("toggle_functions", [
        {"function": "view_balance", "active": True},
        {"function": "transfer", "active": True},
    ]))
```

### Post-Process Mode

When `post_process=True`, the AI delivers the response BEFORE actions execute:

```python
# AI says goodbye, THEN hangs up
return FunctionResult(
    "Thank you for calling! Goodbye.",
    post_process=True
).add_action("hangup", {})
```

Without `post_process`, actions execute immediately and may interrupt:

```python
# Hangup might occur before AI finishes speaking
return FunctionResult("Thank you for calling!").add_action("hangup", {})
```

## Methods

### set_response()

Set or update the response text.

```python
result = FunctionResult()
result.set_response("Here's the information you requested.")
return result
```

### add_action()

Add a single action.

```python
def add_action(self, action_name: str, action_data: dict) -> 'FunctionResult'
```

Returns self for method chaining.

```python
return (FunctionResult("Transferring...")
    .add_action("transfer", {"dest": "sip:support@company.com"}))
```

### add_actions()

Add multiple actions at once.

```python
def add_actions(self, actions: list) -> 'FunctionResult'
```

```python
return FunctionResult("Setting up your account.").add_actions([
    {"set_global_data": {"account_id": "12345", "verified": True}},
    {"toggle_functions": [{"function": "view_balance", "active": True}]}
])
```

### connect() (Convenience Method)

Transfer the call to another destination. This is the SDK's purpose-built in-session transfer: in a live session, a document containing `connect` only works when the `transfer` flag rides beside the document — exactly the shape this helper emits (see `execute_swml()` below for the emitted structure).

```python
def connect(self, destination: str, final: bool = True, from_addr: str = None) -> 'FunctionResult'
```

**Parameters:**
- `destination` - Where to transfer: `tel:`/`sip:` URI or a phone number
- `final` - `True`: permanent transfer — the call exits the agent completely and continues at the destination. `False`: temporary transfer — if the far end hangs up, the call returns to the agent to continue the conversation
- `from_addr` - Optional caller ID override

```python
return FunctionResult("Connecting you to sales.").connect(
    "sip:sales@company.com",
    final=True
)
```

The emitted action carries a SWML `connect` document with a `transfer` key beside it (`"true"`/`"false"` from `final`).

### execute_swml()

Execute a SWML document from a function result, optionally exiting the agent.

```python
def execute_swml(self, swml_content, transfer: bool = False) -> 'FunctionResult'
```

**Parameters:**
- `swml_content` - The SWML document as a JSON string, dict, or SDK object
- `transfer` - `True`: the call exits the agent after the document executes

```python
return FunctionResult("One moment.").execute_swml(
    {"version": "1.0.0", "sections": {"main": [
        {"play": {"url": "https://example.com/wait.mp3"}}
    ]}}
)
```

The emitted action carries the document under `SWML` with `transfer` as a **sibling** key — the same shape `connect()` emits:

```python
{"SWML": { ...document... }, "transfer": "true"}
```

`transfer` is not a SWML key, so it must sit beside the document, not inside it.

### tap()

Start streaming call audio to an external destination.

```python
def tap(self, uri: str, control_id: str = None, direction: str = "both",
        codec: str = "PCMU", rtp_ptime: int = 20, status_url: str = None) -> 'FunctionResult'
```

**Parameters:**
- `uri` - Where to send the audio: `rtp://host:port`, `ws://`, or `wss://`
- `control_id` - Identifier for stopping this tap later (auto-generated if omitted)
- `direction` - `"speak"` (what the party says), `"listen"` (what the party hears), or `"both"` (default). These are the only valid values, and `direction` is always emitted: the underlying SWML verb defaults to `"speak"` when the key is omitted, which would tap less than the helper's documented `"both"`
- `codec` - `"PCMU"` (default) or `"PCMA"`
- `rtp_ptime` - RTP packetization time in milliseconds (default 20)
- `status_url` - Optional status webhook URL

```python
return FunctionResult("Starting quality monitoring.").tap(
    "wss://monitor.example.com/tap",
    direction="both"
)
```

## Action Reference

### transfer

Transfer the call to another destination.

```python
.add_action("transfer", {
    "dest": "tel:+15551234567"  # Phone number
})

.add_action("transfer", {
    "dest": "sip:user@domain.com"  # SIP address
})
```

### hangup

End the call.

```python
.add_action("hangup", {})

.add_action("hangup", {
    "reason": "customer_request"  # Optional reason
})
```

### play

Play an audio file.

```python
# Single file
.add_action("play", {
    "url": "https://example.com/audio.mp3"
})

# Multiple files in sequence
.add_action("play", {
    "urls": [
        "https://example.com/greeting.mp3",
        "https://example.com/menu.mp3"
    ]
})

# Text-to-speech
.add_action("play", {
    "url": "say:Thank you for your patience."
})
```

### set_global_data

Update conversation state accessible to the AI.

```python
.add_action("set_global_data", {
    "customer_id": "12345",
    "customer_name": "John Smith",
    "verified": True,
    "preferences": {
        "contact_method": "email"
    }
})
```

The AI can reference this data in subsequent turns.

### toggle_functions

Enable or disable functions dynamically.

`toggle_functions` is an array of `{function, active}` objects. `active` defaults to `true`. It only changes functions that share the caller's `meta_data_token`.

```python
.add_action("toggle_functions", [
    {"function": "transfer_funds", "active": True},
    {"function": "view_transactions", "active": True},
    {"function": "delete_account", "active": False},
])
```

`settings` changes only the keys you name, for the rest of the call, including across steps. Every other setting, including one set on `prompt`, keeps its current value. A key the model doesn't accept is ignored. It needs `params.swaig_allow_settings` (default `true`). `unset_global_data` and `unset_meta_data` take a string or an array of keys. `user_event` sends an object to the connected client, which the Browser SDK receives on the call with `call.subscribe("user_event")`. `transfer` accepts an object, or a string shorthand for `transfer.dest`.

`hold` is a number of seconds, a duration string such as `"5m"`, or an object whose `timeout` is either. The default is 300 seconds. A timeout outside 0 to 900 seconds falls back to 300. During hold, speech detection is paused and the agent does not respond. There is no unhold SWAIG action, because the agent is inactive during hold. To end a hold before its timeout, use the Calling API `calling.ai_unhold` command.

`change_step` names a step in the current context. It does not have to be in `valid_steps`. Naming the step the agent is already in starts that step over: its text is rebuilt from the current variables, so a `set_global_data` in the same result is reflected whatever the action order, its `history` mode runs again, and its functions are set again.

`say` is text the agent speaks. The caller can interrupt it. The model receives it as the agent's own words, right after the function result: in full when it played, cut where the caller stopped hearing it, or `…` when it never played. Words the caller said before the `say` began are placed before it, and words said while or after it played come after it. On realtime models, the model speaks the text itself.

`no_barge_next_response` set to `true` or a true string makes the next spoken reply play in full. It holds from the start of the next model request until a reply that speaks has played. The caller's words, short acknowledgements included, are held and delivered after it. They don't cut the reply or cancel its request. `interrupt_on_noise` doesn't cut it; DTMF does. It holds for at most 30 seconds from the request's start while the agent isn't speaking. A reply still playing then is held to its end. A reply that only calls a function leaves it for the next reply. Semantic gates see the reply as cut where the caller's words began. A number such as `1` is ignored. Not on realtime models.

`semantic_gate_mark` sets a mark a gate's `since` judges from. See [Semantic gates](../../workflows/ai-agent-functions.md#semantic-gates).

`back_to_back_functions` lasts for the rest of the call. `"forever"` (the default) lets the model chain function calls. `false` makes the model answer in words after a function result. `true`, while chaining is off, allows one more chained call and doesn't change `"forever"`. Any other value is ignored. The post-prompt and a `summarize_conversation` summary always run with `"forever"`. Not on realtime models.

`extensive_data` sets how long the model keeps this function's result. Without it, a result over 1024 bytes is available for the rest of its turn, including the function calls and retries after it. Once the caller speaks after a reply that played out, the model sees `The appropriate answer was provided.` in its place. A smaller result stays for the whole call. `true` keeps the result for its turn only, whatever its size. `false` keeps it for the whole call, whatever its size. It also works from a `post_process` response. Not on realtime models.

`change_voice` changes the current language's voice for the rest of the call. It takes a voice string such as `elevenlabs.adam`, an array of up to 8 voice strings, or an object with `voice` set to either. In an array, the first voice speaks and the rest become its fallbacks, replacing the language's own. A single voice string keeps the language's fallbacks. Either way the fallbacks start over from the first.

`add_dynamic_hints` adds speech-recognition hints during the call, in the same forms as `ai.hints`: strings, or objects with `hint`, or `pattern` and `replace`. Where the recognizer accepts hints during a call, the new list (the agent's hints, then the dynamic ones) is applied between turns without restarting recognition. Otherwise recognition restarts. `clear_dynamic_hints` must be `true`. Any other value, including an empty object, is ignored. Not on realtime models.

`end_of_speech_timeout` and `speech_event_timeout` change those params. A number is milliseconds. A string is a duration such as `"1.5s"` or `"500ms"`. The value must be above 0.

`wait_for_user` makes the agent wait for the caller before it takes its turn. Set after the caller has spoken, the agent waits up to `attention_timeout`, then takes its turn as after any silence. Set before the caller's first words, it waits up to `outbound_attention_timeout` and ends the call when that runs out. A number counts caller turns: each one lowers it by one, and the agent waits while it is `1`. So `1` is the same as `true`, and `2` or `"answer_first"` starts the wait after the caller's next turn. `0` cancels an earlier wait. `false` doesn't.

### playback_bg

Start background audio (e.g., hold music).

```python
.add_action("playback_bg", {
    "file": "https://example.com/hold-music.mp3",
    "wait": True  # Wait for audio to finish
})
```

### stop_playback_bg

Stop background audio.

```python
.add_action("stop_playback_bg", {})
```

### send_sms

Send an SMS message.

```python
.add_action("send_sms", {
    "to": "+15551234567",
    "from": "+15559876543",
    "body": "Your verification code is 123456"
})
```

### send_mms

Send an MMS message with media.

```python
.add_action("send_mms", {
    "to": "+15551234567",
    "from": "+15559876543",
    "body": "Here's your receipt",
    "media": ["https://example.com/receipt.pdf"]
})
```

### user_input

Adds text to the conversation as the caller's turn, as if the caller had said it, and the agent answers it. Works on realtime models too.

```python
.add_action("user_input", "I would like to speak to a manager")
```

### context_switch

Switch to a different conversation context.

```python
.add_action("context_switch", {
    "context": "verification",
    "data": {"attempt": 1}
})
```

### swml

Execute arbitrary SWML.

```python
.add_action("swml", {
    "sections": {
        "main": [
            {"play": {"url": "https://example.com/audio.mp3"}},
            {"hangup": {}}
        ]
    }
})
```

## Common Patterns

### Lookup and Respond

```python
@AgentBase.tool(
    name="get_balance",
    description="Get account balance",
    parameters={"account_id": {"type": "string", "description": "Account ID"}}
)
def get_balance(self, args, raw_data):
    account_id = args.get("account_id")
    balance = self.db.get_balance(account_id)

    return FunctionResult(
        f"Your current balance is ${balance:.2f}. "
        "Would you like to make a payment?"
    )
```

### Transfer with Context

```python
@AgentBase.tool(
    name="escalate",
    description="Transfer to human agent",
    parameters={
        "reason": {"type": "string", "description": "Reason for transfer"}
    }
)
def escalate(self, args, raw_data):
    reason = args.get("reason", "Customer requested transfer")

    # Store context for the human agent
    return (FunctionResult(
        "I'll connect you with a specialist who can help. "
        "Please hold for a moment."
    )
    .add_action("set_global_data", {"transfer_reason": reason})
    .add_action("transfer", {"dest": "sip:support@company.com"}))
```

### Conditional Actions

```python
@AgentBase.tool(
    name="process_request",
    description="Process customer request",
    parameters={
        "request_type": {"type": "string", "description": "Type of request"}
    }
)
def process_request(self, args, raw_data):
    request_type = args.get("request_type")

    result = FunctionResult()

    if request_type == "cancel":
        result.set_response("Your service has been cancelled.")
        result.add_action("send_sms", {
            "to": raw_data.get("caller_id_num"),
            "body": "Your cancellation has been confirmed."
        })

    elif request_type == "upgrade":
        result.set_response("Let me connect you with our sales team.")
        result.add_action("transfer", {"dest": "sip:sales@company.com"})

    else:
        result.set_response("I've noted your request. Is there anything else?")

    return result
```

### Multi-Step Verification

```python
@AgentBase.tool(
    name="verify_pin",
    description="Verify customer PIN",
    parameters={"pin": {"type": "string", "description": "4-digit PIN"}}
)
def verify_pin(self, args, raw_data):
    pin = args.get("pin")
    caller = raw_data.get("caller_id_num")

    if self.verify_customer_pin(caller, pin):
        return (FunctionResult(
            "Thank you, your identity has been verified. "
            "How can I help you today?"
        )
        .add_action("set_global_data", {"verified": True})
        .add_action("toggle_functions", [
            {"function": "view_balance", "active": True},
            {"function": "transfer_funds", "active": True},
            {"function": "view_transactions", "active": True},
        ]))
    else:
        attempts = raw_data.get("global_data", {}).get("pin_attempts", 0) + 1

        if attempts >= 3:
            return (FunctionResult(
                "Too many incorrect attempts. "
                "For your security, I'll connect you with an agent."
            )
            .add_action("transfer", {"dest": "sip:security@company.com"}))

        return (FunctionResult(
            f"That PIN doesn't match. You have {3 - attempts} attempts remaining. "
            "Please try again."
        )
        .add_action("set_global_data", {"pin_attempts": attempts}))
```

### Graceful Call Ending

```python
@AgentBase.tool(
    name="end_call",
    description="End the conversation politely",
    parameters={}
)
def end_call(self, args, raw_data):
    return FunctionResult(
        "Thank you for calling! Have a great day. Goodbye!",
        post_process=True  # Let AI finish speaking before hangup
    ).add_action("hangup", {})
```

### Background Music During Processing

```python
@AgentBase.tool(
    name="long_operation",
    description="Perform a long-running operation",
    parameters={"data": {"type": "string", "description": "Data to process"}}
)
def long_operation(self, args, raw_data):
    # Start hold music
    result = FunctionResult("Please hold while I process that.")
    result.add_action("playback_bg", {
        "file": "https://example.com/hold-music.mp3"
    })

    # Do the work (in real implementation, this would be async)
    processed = self.process_data(args.get("data"))

    # Stop music and respond
    result.add_action("stop_playback_bg", {})
    result.set_response(f"All done! {processed}")

    return result
```

## Serialization

`FunctionResult` serializes to JSON for the SWAIG protocol:

```python
result = (FunctionResult("Hello!")
    .add_action("set_global_data", {"greeted": True}))

# Serializes to:
{
    "response": "Hello!",
    "action": [
        {"set_global_data": {"greeted": True}}
    ]
}
```

With post_process:

```python
result = FunctionResult("Goodbye!", post_process=True).add_action("hangup", {})

# Serializes to:
{
    "response": "Goodbye!",
    "action": [
        {"hangup": {}}
    ],
    "post_process": true
}
```

`post_process` is serialized as a top-level key, and only when there are actions to defer — with no actions it is omitted.

## Best Practices

1. **Always provide a response** - Even for action-only results, give the user feedback
2. **Use post_process for goodbyes** - Ensures the AI finishes speaking before hangup
3. **Chain actions logically** - Actions execute in order, plan accordingly
4. **Keep responses conversational** - The response becomes the AI's speech
5. **Handle errors gracefully** - Return helpful error messages, not exceptions
