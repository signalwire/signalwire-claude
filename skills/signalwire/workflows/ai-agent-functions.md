# AI Agent Functions

## Overview

Build powerful SWAIG (SignalWire AI Gateway) functions that extend your AI agents with external data, business logic, and call control. This guide covers function patterns, metadata usage, and advanced techniques.

## Related Workflows

- [Voice AI](voice-ai.md) - Overview and decision guide
- [AI Agent SDK Basics](ai-agent-sdk-basics.md) - Python SDK fundamentals
- [AI Agent Prompting](ai-agent-prompting.md) - Best practices for prompts
- [AI Agent Deployment](ai-agent-deployment.md) - Production deployment
- [Webhooks & Events](webhooks-events.md) - Testing with webhook.site

## SWAIG Basics

SWAIG allows your AI agent to call server-side functions via HTTP POST.

### How SWAIG Works

1. AI decides it needs to call a function (e.g., "check_balance")
2. SignalWire sends HTTP POST to your SWAIG endpoint
3. Your server processes the request and returns JSON
4. AI receives the response and continues the conversation

On standard (text) models, the model may make up to 18 function calls in a row without answering the caller. The 19th is refused, the model is told to answer out loud with what it already has, and its next request asks for no function call. The count starts over when the model answers in words and waits for the caller. The same call, same function and arguments, made a third time is refused. When gates blocked the last attempt, the refusal says the function never ran, to speak to the caller as the block said, and that it can call the function again once the caller has answered. A refused repeat plays no filler. A call to a function that can't run right now (switched off, used up, not in the current step's functions, or a name the agent doesn't have) runs nothing. The result says so and lists the tools available now, and, for a function another step in the current context offers, the steps that offer it. Change that wording with `unavailable_function_response`.

When a reply writes a function call as text instead of making it, such as `confirm_change{"revision": 4}`, that text and the rest of the reply aren't spoken, and the request is sent again silently. A second time, the turn goes to `rescue_model`. A reply counts as writing a call when it has an offered function's name followed by `{` or `(`, or the name of an offered function that contains an underscore, followed by anything. The model can't say a function name that contains an underscore aloud. A line the model writes just before its function call isn't spoken if it hasn't reached speech when the call arrives; the function's filler plays instead. The rest of a sentence the caller already heard begin is finished.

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

The request also carries `model` and `turn` (counted once per model turn the caller triggered). When the agent has steps or contexts it includes `step` and `context`. `language` is the caller's detected language under `multilingual`, otherwise the current voice's language code. `tool_call_id` is the model provider's id for this call. A request sent again after a connection error or a `5xx` keeps the same id, so an endpoint can tell a resend from a new call. Each call the model makes has its own id. `tool_call_id` is omitted when the provider gave no id, and on requests the platform makes on its own, such as `startup_hook` and `hangup_hook`.

### SWAIG Response Format

```json
{
  "response": "The account balance for account 12345 is $1,234.56",
  "action": []
}
```

## Function Definition Patterns

### Pattern 1: SDK Tool Decorator

```python
from signalwire import AgentBase
from signalwire import FunctionResult

class MyAgent(AgentBase):
    @AgentBase.tool(
        name="check_balance",
        description="Check account balance for a customer",
        parameters={
            "account_number": {
                "type": "string",
                "description": "The customer's account number"
            }
        }
    )
    def check_balance(self, args, raw_data):
        """Check account balance"""
        account_number = args.get("account_number")
        # Database lookup...
        return FunctionResult(f"Account {account_number} has a balance of $1,234.56")
```

### Pattern 2: SWML Function Metadata

```yaml
version: 1.0.0
sections:
  main:
    - answer: {}
    - ai:
        prompt:
          text: "You are a banking assistant. Help customers check balances and transfer funds."
        post_prompt_url: "https://example.com/summary"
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

### Pattern 3: Flask SWAIG Endpoint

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

## MCP Servers as Tool Providers

An agent can import tools from Model Context Protocol servers. Tools are discovered at session start and registered as SWAIG functions, so the model sees **one unified tool list** — you do not have to choose between MCP and webhook functions.

Docs: `/docs/swml/reference/calling/ai/swaig`

```yaml
SWAIG:
  mcp_servers:
    - url: https://mcp.example.com/tools
      headers:
        Authorization: "Bearer <token>"   # sent as written; ${...} is not expanded
      resources: true
      resource_vars:
        customer_id: "cust_123"           # fills {customer_id} in resource URIs; not ${} expansion
  functions:
    - function: getWeather
      description: look up weather
      web_hook_url: https://myapp.com/swaig
```

| Field | Type | Notes |
|-------|------|-------|
| `mcp_servers[].url` | string, required | |
| `mcp_servers[].headers` | object | **Auth tokens go here — there is no separate auth field.** Values are sent as written; `${...}` is not expanded |
| `mcp_servers[].resources` | boolean, default `false` | Fetch MCP resources in addition to tools |
| `mcp_servers[].resource_vars` | object | Values for `{name}` placeholders in resource URIs. Used as written; a placeholder with no key is left as-is. Used only when `resources` is enabled |

If MCP tools never appear, check that `SWAIG` is an object: see [Gotchas](#gotchas).

## SWAIG Includes — Remote Function Discovery

Pull a function list from a remote URL at session start instead of declaring every function inline. Useful for sharing one tool catalog across several agents.

Docs: `/docs/swml/reference/calling/ai/swaig/includes`

```yaml
SWAIG:
  includes:
    - url: https://myapp.com/swaig/catalog
      functions: [lookup_order, cancel_order]
      auth_user: user
      auth_password: pass
      meta_data:
        tenant: acme
```

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `url` | string | yes | Where the remote functions are defined |
| `functions` | string[] | yes | Names which functions to import |
| `auth_user` | string | no | HTTP basic auth |
| `auth_password` | string | no | HTTP basic auth |
| `meta_data` | object | no | Key-value pairs passed through to the remote functions |

**`functions` is required, and it is a filter you write, not a discovery wildcard.** During initialization SWAIG sends a signature request listing exactly these names to your `url`, and your server returns the matching definitions. A name you leave out is not imported; there is no "give me everything" form.

**The signature request** always carries `action: "get_signature"` and `content_type: "text/swaig"`, plus optional `project_id`, `space_id` and your `meta_data`. Your endpoint may reply with an array of definitions, a single definition, or an object of `{functions, defaults}` — and should return definitions matching the shape of `SWAIG.functions` whether or not they were specifically asked for. A request sent during a call carries `X-Signalwire-Signature` and `X-Signalwire-SHA256-Signature`. Payload reference: `/docs/apis/rest/webhooks/swaig-signature-request`.

The fetch happens **when the SWML document loads**, before any interaction with the caller. If your catalog endpoint is slow or down, that cost lands on call setup.

Compare with [`mcp_servers`](#mcp-servers-as-tool-providers): includes pull SWAIG function definitions from an endpoint you control and speak SWAIG's own signature protocol; MCP servers speak MCP and get translated. Both end up in the same unified tool list the model sees.

## FunctionResult Actions

Return SWML actions from functions to control the call:

### Basic Response

```python
return FunctionResult("Tell the caller the weather in Seattle is sunny and 72°F.")
```

`response` is a prompt injected into the model's context, not text spoken verbatim. For exact words, use the `say` action. The caller can interrupt a `say`, as they can a reply. The model receives that text as its own words, right after the function result: in full when it played, cut where the caller stopped hearing it, or `…` when it never played. The `response` doesn't need to repeat it. On realtime models, the model speaks the text itself.

### Response with Play Action

```python
result = FunctionResult("Tell the caller to hold while you transfer them.")
result.add_action("play", {"url": "https://example.com/hold-music.mp3"})
return result
```

### Response with Transfer

```python
result = FunctionResult("Transferring you to sales now")
result.add_action("play", {"url": "say:Please hold"})
result.add_action("transfer", {"dest": "tel:+15551234567"})
return result
```

### Chained Actions (Fluent API)

```python
return (FunctionResult("Processing your payment")
    .add_action("play", {"url": "https://example.com/processing.mp3"})
    .add_action("hangup", {}))
```

### Common Actions

**play** - Play audio:
```python
result.add_action("play", {"url": "say:Please wait"})
result.add_action("play", {"url": "https://example.com/audio.mp3"})
result.add_action("play", {"url": "silence:2.0"})  # 2 seconds of silence
```

**transfer** - Transfer call:
```python
result.add_action("transfer", {"dest": "tel:+15551234567"})
result.add_action("transfer", {"dest": "sip:agent@example.com"})
```

**hangup** - End call:
```python
result.add_action("hangup", {})
```

**set_meta_data** - Store metadata:
```python
result.add_action("set_meta_data", {
    "customer_verified": True,
    "account_id": "12345"
})
```

**toggle_functions** - Array of `{function, active}`. It only changes functions that share the caller's `meta_data_token`:
```python
result.add_action("toggle_functions", [
    {"function": "send_verification_code", "active": False},
    {"function": "process_payment", "active": True},
])
```

**settings** - Changes only the keys you name, for the rest of the call, including across steps. Every other setting, including one set on `prompt`, keeps its current value. A key the model doesn't accept is ignored. Needs `params.swaig_allow_settings` (default `true`).

**unset_global_data / unset_meta_data** - A key string, or an array of keys.

**user_event** - Object sent to the client connected to the call.

**transfer** - An object with `dest`, or a string that is shorthand for `transfer.dest`. A boolean is only the sibling of a `SWML` action.

For complete action reference, see: [reference/sdk/function-result.md](../reference/sdk/function-result.md)

## Progressive Knowledge Building

Use metadata to build knowledge across function calls:

```javascript
// In SWAIG function
const ticketNumbers = tickets.map(t => t.number);

// Return with metadata
res.json({
  response: "Here are your open tickets: " + ticketNumbers.join(', '),
  metadata: {
    open_tickets: ticketNumbers
  }
});

// Later function can access
if (metadata.open_tickets.includes(ticketNumber)) {
  // Allow operation
}
```

**Python SDK version:**

```python
class SupportAgent(AgentBase):
    def __init__(self):
        super().__init__(name="support")
        self.session_data = {}

    @AgentBase.tool(
        name="list_tickets",
        description="List open support tickets",
        parameters={}
    )
    def list_tickets(self, args, raw_data):
        # Get tickets from database
        tickets = database.get_tickets(user_id=self.session_data.get('user_id'))
        ticket_numbers = [t['number'] for t in tickets]

        # Store in session for later use
        self.session_data['open_tickets'] = ticket_numbers

        return (FunctionResult(f"You have {len(tickets)} open tickets: {', '.join(ticket_numbers)}")
            .add_action("set_meta_data", {"open_tickets": ticket_numbers}))

    @AgentBase.tool(
        name="close_ticket",
        description="Close a support ticket",
        parameters={
            "ticket_number": {"type": "string", "description": "Ticket number to close"}
        }
    )
    def close_ticket(self, args, raw_data):
        ticket_number = args.get("ticket_number")

        # Verify ticket exists in session
        if ticket_number not in self.session_data.get('open_tickets', []):
            return FunctionResult("That ticket number doesn't exist or is already closed.")

        # Close ticket
        database.close_ticket(ticket_number)

        return FunctionResult(f"Ticket {ticket_number} has been closed.")
```

**Use cases:**
- Session state
- Authentication tokens
- Previous interactions
- Conditional permissions

## Metadata for Security

**Critical Pattern:** Keep sensitive data OUT of the LLM context:

### What to Store in Metadata

- Customer information → metadata
- Payment details → metadata + SWML Pay
- Authentication tokens → metadata
- Account balances → metadata

SWAIG functions can access metadata, but AI cannot see it directly.

### Example: Secure Authentication

```python
@AgentBase.tool(
    name="verify_customer",
    description="Verify customer identity",
    parameters={
        "account_number": {"type": "string", "description": "Account number"},
        "pin": {"type": "string", "description": "4-digit PIN"}
    }
)
def verify_customer(self, args, raw_data):
    account_number = args.get("account_number")
    pin = args.get("pin")

    # Verify credentials
    customer = database.verify(account_number, pin)

    if customer:
        # Store sensitive data in metadata (NOT visible to AI)
        return (FunctionResult("Identity verified. How can I help you?")
            .add_action("set_meta_data", {
                "verified": True,
                "customer_id": customer['id'],
                "account_balance": customer['balance'],
                "customer_tier": customer['tier']
            }))
    else:
        return FunctionResult("I couldn't verify your identity. Please try again.")

@AgentBase.tool(
    name="get_balance",
    description="Get current account balance",
    parameters={}
)
def get_balance(self, args, raw_data):
    # Access metadata from raw_data
    meta = raw_data.get('meta_data', {})

    if not meta.get('verified'):
        return FunctionResult("Please verify your identity first.")

    # Balance is in metadata, not passed through AI
    balance = meta.get('account_balance')
    return FunctionResult(f"Your current balance is ${balance:.2f}")
```

### Metadata Token for Scoped Access

```yaml
functions:
  - name: payment_function
    metadata_token: "payments_only"
  - name: account_lookup
    metadata_token: "general"
```

Functions can only access metadata matching their token.

## DataMap - Server-Side Functions

For functions that don't need local processing, use DataMap to call external APIs directly:

### Weather Lookup via API

```python
from signalwire import DataMap

# Weather lookup via API
weather_func = (DataMap("get_weather")
    .purpose("Get current weather for a city")
    .parameter("city", "string", "City name", required=True)
    .webhook("GET", "https://api.weather.com/v1/current?q=${args.city}&key=API_KEY")
    .output(FunctionResult(
        "The weather in ${input.args.city} is ${condition} "
        "and ${temp_f}°F"
    ))
)

agent.register_swaig_function(weather_func.to_swaig_function())
```

### Pattern-Based Responses with Expressions

```python
# Playback control without API calls
playback_control = (DataMap("control_playback")
    .purpose("Control audio playback - start or stop")
    .parameter("command", "string", "The command: 'start' or 'stop'", required=True)
    .parameter("filename", "string", "Audio file to play", required=False)

    .expression(
        "${args.command}",
        r"start.*",
        FunctionResult("Starting playback").add_action(
            "playback_bg", {"file": "${args.filename}"}
        )
    )

    .expression(
        "${args.command}",
        r"stop.*",
        FunctionResult("Stopping playback").add_action(
            "stop_playback_bg", {}
        )
    )
)
```

For advanced DataMap features (array processing, webhooks with `.fallback_output()` in Python or `.fallbackOutput()` in TypeScript), see: [reference/sdk/datamap-advanced.md](../reference/sdk/datamap-advanced.md)

## Function Chaining

Execute multiple functions in sequence:

```python
@AgentBase.tool(
    name="book_appointment",
    description="Book an appointment",
    parameters={
        "date": {"type": "string", "description": "Appointment date"},
        "time": {"type": "string", "description": "Appointment time"}
    }
)
def book_appointment(self, args, raw_data):
    date = args.get("date")
    time = args.get("time")

    # Book appointment
    appointment_id = database.create_appointment(date, time)

    # Return response and enable confirmation function
    return (FunctionResult(f"I've reserved {date} at {time} for you.")
        .add_action("set_meta_data", {"appointment_id": appointment_id})
        .add_action("toggle_functions", [
            {"function": "confirm_appointment", "active": True},
            {"function": "cancel_appointment", "active": True},
        ]))

@AgentBase.tool(
    name="confirm_appointment",
    description="Confirm the booked appointment",
    parameters={}
)
def confirm_appointment(self, args, raw_data):
    meta = raw_data.get('meta_data', {})
    appointment_id = meta.get('appointment_id')

    database.confirm_appointment(appointment_id)

    # Disable both functions after confirmation
    return (FunctionResult("Your appointment is confirmed. You'll receive a reminder 24 hours before.")
        .add_action("toggle_functions", [
            {"function": "confirm_appointment", "active": False},
            {"function": "cancel_appointment", "active": False},
        ]))
```

## Common Function Patterns

### Pattern 1: Multi-Factor Authentication

```python
@AgentBase.tool(
    name="send_verification_code",
    description="Send a verification code to the customer",
    parameters={}
)
def send_verification_code(self, args, raw_data):
    meta = raw_data.get('meta_data', {})
    phone = meta.get('from')

    # Generate and send code
    code = generate_code()
    send_sms(phone, f"Your verification code is {code}")

    # Store code in session (not metadata - AI doesn't need it)
    self.session_data['verification_code'] = code
    self.session_data['code_expiry'] = time.time() + 300  # 5 minutes

    # Disable this function, enable verify function
    return (FunctionResult("I've sent a verification code to your phone.")
        .add_action("toggle_functions", [
            {"function": "send_verification_code", "active": False},
            {"function": "verify_code", "active": True},
        ]))

@AgentBase.tool(
    name="verify_code",
    description="Verify the code provided by the customer",
    parameters={
        "code": {"type": "string", "description": "6-digit verification code"}
    }
)
def verify_code(self, args, raw_data):
    provided_code = args.get("code")
    stored_code = self.session_data.get('verification_code')
    expiry = self.session_data.get('code_expiry', 0)

    # Check expiration
    if time.time() > expiry:
        return FunctionResult("The code has expired. Please request a new one.")

    # Verify code
    if provided_code == stored_code:
        return (FunctionResult("Verification successful.")
            .add_action("set_meta_data", {"verified": True})
            .add_action("toggle_functions", [
                {"function": "verify_code", "active": False},
            ]))
    else:
        return FunctionResult("That code is incorrect. Please try again.")
```

**Best Practices:**
- Store session data in instance variables
- Never echo codes back to user
- Limit verification attempts
- Expire codes after time limit

### Pattern 2: Call Transfer with Context

```python
@AgentBase.tool(
    name="transfer_to_human",
    description="Transfer the call to a human agent in a specific department",
    parameters={
        "department": {
            "type": "string",
            "description": "Department to transfer to",
            "enum": ["sales", "support", "billing"]
        }
    }
)
def transfer_to_human(self, args, raw_data):
    """Transfer call to human agent"""
    department = args.get("department")
    meta = raw_data.get('meta_data', {})

    dept_numbers = {
        'sales': '+15551111111',
        'support': '+15552222222',
        'billing': '+15553333333'
    }

    number = dept_numbers.get(department, '+15550000000')

    # Build context for screen pop
    context = {
        'customer_name': meta.get('customer_name'),
        'issue': meta.get('issue_summary'),
        'call_id': meta.get('call_id')
    }

    # Send context to CRM/screen pop system
    crm.send_screen_pop(number, context)

    # Return SWML action to transfer
    return (FunctionResult(f"Transferring you to {department or 'a representative'}")
        .add_action("play", {"url": f"say:Please hold while I transfer you to {department or 'our team'}"})
        .add_action("transfer", {"dest": f"tel:{number}"}))
```

**Preserve Context Through Transfers:**
- 72% of customers expect agents to know who they are
- Use SWAIG functions to collect information
- Pass context through metadata and variables
- Implement screen pop for human agents
- Never make customers repeat themselves

### Pattern 3: Database Integration

```python
import sqlite3

class OrderAgent(AgentBase):
    def __init__(self):
        super().__init__(name="order-agent")
        self.db = sqlite3.connect('orders.db')

    @AgentBase.tool(
        name="check_order_status",
        description="Check the status of a customer's order",
        parameters={
            "order_number": {"type": "string", "description": "Order number"}
        }
    )
    def check_order_status(self, args, raw_data):
        order_number = args.get("order_number")

        cursor = self.db.cursor()
        cursor.execute(
            "SELECT status, shipped_date, delivery_date FROM orders WHERE order_number = ?",
            (order_number,)
        )

        result = cursor.fetchone()

        if result:
            status, shipped_date, delivery_date = result
            return FunctionResult(
                f"Order {order_number} is {status}. "
                f"It shipped on {shipped_date} and will arrive by {delivery_date}."
            )
        else:
            return FunctionResult(
                f"I couldn't find order {order_number}. Could you double-check the order number?"
            )
```

### Pattern 4: External API Integration

```python
import requests

@AgentBase.tool(
    name="get_stock_price",
    description="Get current stock price",
    parameters={
        "symbol": {"type": "string", "description": "Stock ticker symbol"}
    }
)
def get_stock_price(self, args, raw_data):
    symbol = args.get("symbol").upper()

    try:
        response = requests.get(
            f"https://api.stockmarket.com/v1/quote/{symbol}",
            headers={"Authorization": f"Bearer {API_KEY}"},
            timeout=5
        )

        if response.status_code == 200:
            data = response.json()
            price = data['price']
            change = data['change']

            return FunctionResult(
                f"{symbol} is trading at ${price:.2f}, "
                f"{'up' if change > 0 else 'down'} ${abs(change):.2f} today."
            )
        else:
            return FunctionResult(f"I couldn't find stock information for {symbol}.")

    except Exception as e:
        logging.error(f"Stock API error: {e}")
        return FunctionResult("I'm having trouble accessing stock prices right now.")
```

### Pattern 5: Error Handling

```python
@AgentBase.tool(
    name="lookup_order",
    description="Look up order status",
    parameters={
        "order_number": {"type": "string", "description": "Order number"}
    }
)
def lookup_order(self, args, raw_data):
    """Look up order status"""
    try:
        order_number = args.get("order_number")
        order = self.database.get_order(order_number)

        if order:
            return FunctionResult(f"Order {order_number} is {order.status}")
        else:
            return FunctionResult(
                f"I couldn't find order {order_number}. Could you double-check the order number?"
            )

    except Exception as e:
        # Log error but don't expose to user
        logging.error(f"Order lookup error: {e}")
        return FunctionResult(
            "I'm having trouble accessing the order system. "
            "Let me transfer you to someone who can help."
        )
```

## Testing Functions

### Testing with webhook.site

**For Development:**
1. Get temporary URL from webhook.site
2. Set as function web_hook
3. Inspect payloads in real-time
4. Iterate on implementation

```python
# Use webhook.site for testing SWAIG functions

# 1. Go to webhook.site and get temporary URL
# 2. Configure in SWML:

functions:
  - name: create_ticket
    purpose: "Create support ticket"
    web_hook: "https://webhook.site/unique-id-here"
    parameters:
      - name: title
        type: string
      - name: description
        type: string

# 3. Test AI agent
# 4. View payload in webhook.site
# 5. Iterate on response format
```

**After verifying payload structure:**

```python
@app.route('/swaig/create-ticket', methods=['POST'])
def create_ticket():
    data = request.json

    # data structure verified via webhook.site
    function_name = data.get('function')
    args = data.get('argument', {})

    if function_name == 'create_ticket':
        ticket = github.create_issue(
            title=args.get('title'),
            body=args.get('description')
        )

        return jsonify({
            "response": f"Ticket #{ticket.number} created successfully",
            "metadata": {
                "ticket_id": ticket.number,
                "url": ticket.html_url
            }
        })
```

This is invaluable for debugging SWAIG function payloads without deploying code.

For more webhook testing patterns, see: [Webhooks & Events](webhooks-events.md)

## Advanced Techniques

### DataSphere Integration (RAG)

**Knowledge Base Access** for AI agents:

```yaml
functions:
  - name: lookup_info
    purpose: "Get information from knowledge base"
    data_map:
      webhooks:
        - url: "https://api.signalwire.com/api/datasphere/search"
          method: POST
          headers:
            Authorization: "Basic <base64-encoded-credentials>"
          body:
            query: "%{args.question}"
            document_id: "your-document-id"
          output:
            response: "%{chunks[0].text}"
```

**Ingest.** [`POST /api/datasphere/documents`](https://signalwire.com/docs/apis/rest/documents/create-document) accepts PDF, plain text, and Markdown from a public `http` or `https` URL, up to 10 MB. DataSphere downloads the file from that URL.

A PDF is recognized from its content. Word or Excel returns `422` even when served as `text/plain`. Text is identified by `Content-Type` (`text/plain`, `text/markdown`, `text/x-markdown`, or `text/x-web-markdown`), or by extension when that header is missing or `application/octet-stream`. An extension that names a more specific text type also overrides `text/plain`: `.md` served as `text/plain` is accepted as Markdown, while `.csv`, `.json`, or `.xml` served that way returns `422`. The filename, taken from `Content-Disposition` or the last segment of the URL path, must have a supported extension or none, so a PDF served from `/download.php` returns `422`.

`chunking_strategy` defaults to `sentence`, which groups up to `max_sentences_per_chunk` sentences. `sliding` takes a word window with overlap. `paragraph` splits on blank lines. `page` makes one chunk per PDF page; plain text and Markdown have no pages, so they fall back to a blank-line split, like `paragraph`. Markdown is chunked as written, so chunks keep their markup. `split_newlines` applies only to `sentence`: when `true`, a line break also ends a sentence; the default `false` ends sentences on punctuation only.

Status moves from `submitted` to `in_progress`, then to `completed`, or to `failed` when a chunk can't be indexed (for example, because it is too long). A file with no extractable text stays `in_progress`: see [Gotchas](#gotchas).

**Use Cases:**
- Medical information lookup (HIPAA-compliant)
- Product documentation search
- FAQ retrieval
- Policy information

### End-of-call summary

`post_prompt_url` is where the end-of-call summary report is POSTed. It is not a SWAIG function endpoint.

```yaml
- ai:
    prompt:
      text: "You are now a sales agent"
    post_prompt_url: "https://yourserver.com/summary"
```

## Semantic gates

A semantic gate is a question checked before a SWAIG function runs. A function has 1–8 gates; all are checked at once, about one conversation, so `dialogue`, `history`, and `since` must be the same on every gate. If any fails, the function does not run and the agent gets that gate's `on_fail` (the first failing gate in the list). With no failing gate, the first unclear gate supplies its `on_unclear`. A check that times out, whose decision model failed or gave no usable answer, or whose arguments aren't exactly one JSON object (missing, invalid JSON, trailing text, a repeated key, or a `\u0000` escape), also blocks the function. The agent gets `There is a temporary problem and this could not be completed right now.` The exception is the function's first timeout in a row: the agent is told the check didn't finish in time and to call the function again. Each check the decision model answers is billed whether or not the function then runs; a check with video frames is billed as an image check.

A gated function needs a `description` and a `web_hook_url` (its own or from `SWAIG.defaults`; a function from `includes` takes it from the `defaults` that include returns) or a `data_map`. If any gate is invalid, the function is left out of the agent even with `semantic_gates_enabled` set to `false`. A `calling.error` event with `error_reason` `invalid_semantic_gate` names the function and the reason. The Server SDKs check gates when the tool is defined and raise (Python raises `ValueError`) rather than send a function the platform would leave out. If the first definition of a name has no gates, a later gated definition is dropped and the function runs unchecked, with no `calling.error`. The first definition wins, and includes load before `SWAIG.functions`, so define each gated function once and put the gates in the include that returns it.

Docs: https://signalwire.com/docs/platform/ai/semantic-gates and https://signalwire.com/docs/swml/reference/calling/ai/swaig/functions/gates

| Field | Required | Notes |
|-------|----------|-------|
| `question` | yes | At most 8 KB. Name the input in backticks: `` `conversation` ``, `` `semantic_state` ``, `` `proposed_function` ``, `` `visual_input` ``. Ask one thing per question |
| `threshold` | yes | Above 0 and at most 1. The gate passes when the probability of yes is at or above this. Use `0.9` or higher for an action that is hard to undo. A yes under the threshold fails a yes/no gate and is unclear on a gate with `unclear: true`. A three-way gate shares the probability of yes with unclear, so use about `0.6` where a yes/no gate would use `0.8` |
| `on_fail` | yes | What the agent gets instead of the function result. The response and the action list are filled in once when the call is blocked: `${global_data.*}`, `${args.*}`, the agent's variables, the rest of the request data, and `@{...}` functions. A value brought in is not expanded again. Output that wouldn't parse after expansion is used as written. A `SWML` action keeps its own variable handling. With `post_process: true`, the actions run as expanded at the block. A blocked call's `tool_prompt` reaches realtime models too |
| `unclear` | no | Default `false`. `true` lets the decision model answer unclear when the conversation doesn't settle the question. A no fails. Unclear, or a yes under the threshold, does not run the function and is not an error |
| `on_unclear` | no | Same shape and limits as `on_fail`. Write it to ask again, not to refuse. When unset, the agent gets a built-in result telling it to say what it wasn't sure of and ask again plainly. Two unclear results in a row for the same function and the same `semantic_state` ask again; the third counts as a fail and uses `on_fail`. A changed `semantic_state`, or any other result in between, starts the count over |
| `dialogue` | no | Which conversation the gate judges, case-insensitive. Defaults to the agent's `semantic_gate_dialogue`, which defaults to `window`. `window` sends the newest `history` entries. `proposal` sends only what was said since `semantic_state` last changed, starting at the agent's first turn after that. If the agent has said nothing since, the conversation is empty. With no `semantic_state` set, the window is used |
| `history` | no | How many conversation entries this function's gates read, a whole number from 1 to 100. Defaults to the agent's `semantic_gate_history` |
| `since` | no | A mark name set with the `semantic_gate_mark` action. The gate judges from the agent's first turn after the mark. Until the mark is set, `dialogue` applies |
| `id` | no | 1–64 letters, digits, or underscores, unique on the function. Default ids count, so `gate_2` clashes with a second unnamed gate |
| `criteria` | no | `true` and/or `false` strings for near misses |
| `visual_input` | no | Frames to show the gate: `true` is 1, `false` or `0` is none, a whole number up to 5. No frame means the gate fails |

`gate_fillers` are phrases played during the check. When a function has no `gate_fillers`, `fillers_at_gates` (default `true`) decides whether its regular `fillers` play during the check or only after the gates pass; set it `false` when those fillers announce the action itself. For a function from `includes`, `fillers_at_gates` in the include's `defaults` wins over `SWAIG.defaults`.

Call-wide `ai.params`: `semantic_gates_enabled` (default `true`; `false` skips checks), `semantic_gate_timeout_ms` (default `2500`, range 500–10000, clamped), `semantic_gate_history` (default `20`, range 0–100, clamped).

In the Python SDK, pass `SemanticGate` objects as `gates=` on `define_tool()` or `@tool`; `criteria` is spelled `true_means` / `false_means`. In TypeScript, `new SemanticGate(question, threshold, onFail, { id, visualInput })`. Set the call-wide params with `set_semantic_gates()`. Record a fact the gate should trust with `FunctionResult.set_semantic_state()`, read as `global_data.semantic_state`. The key is matched exactly, so `Semantic_State` isn't read. It replaces the whole state: send every field each time, and `{}` to reset. Other `global_data` reaches the decision model only when a question names it, as `${global_data.key}` or `${key}`, so name only values your application set.

A `set_global_data` that changes `semantic_state`, and a `semantic_gate_mark`, take effect as of the start of the result's action list, so a `say` anywhere in the same list is the first turn judged. Setting the same `semantic_state` again marks nothing. `{}` or `unset_global_data` leaves no proposal. Any change to `semantic_state` starts a new proposal, so keep only the proposal there. `semantic_gate_mark` is 1 to 64 letters, digits, or underscores. Setting a mark again moves it. Marks last for the whole call, and step and context changes don't clear them. A call keeps up to 16 mark names, dropping the oldest past that. An invalid name sets nothing. A step's `history` of `hide`, and `isolate` while that step lasts, also removes the caller's earlier words from what the gate sees.

Each checked call adds a `semantic_gates` record on its `swaig_log` entry. `dialogue` is `window`, `proposal`, or `since:<mark>`. A three-way gate has `choice` of `yes`, `no`, or `unclear`. `unclear_limit` is true when a third unclear in a row became a fail. `dispatched` says whether the function ran. An `outcome` of `unclear` isn't an error.

```python
from signalwire import FunctionResult, SemanticGate

agent.set_semantic_gates(timeout_ms=3000)

agent.define_tool(
    name="cancel_ride",
    description="Cancel the caller's ride",
    parameters={},
    handler=cancel_ride,
    gates=[
        SemanticGate(
            "Has the caller explicitly asked to cancel their ride in `conversation`?",
            threshold=0.95,
            on_fail=FunctionResult(
                tool_result="cancel_ride was not run.",
                tool_prompt="Ask the caller whether they want to cancel the ride.",
            ),
            true_means="The caller says they want to cancel the ride.",
            false_means="The caller asked about cancelling, or said something else.",
            id="explicit_request",
        )
    ],
)
```

The same gate in SWML:

```yaml
gates:
  - id: explicit_request
    question: Has the caller explicitly asked to cancel their ride in `conversation`?
    criteria:
      "true": The caller says they want to cancel the ride.
      "false": The caller asked about cancelling, or said something else.
    threshold: 0.95
    on_fail:
      response:
        tool_result: cancel_ride was not run.
        tool_prompt: Ask the caller whether they want to cancel the ride.
```

## Gotchas

- **A DataSphere document with no extractable text stays `in_progress`.** A scanned PDF with no text layer doesn't move to `failed`.

Some of these behaviors are not on the docs site.

- **`mcp_servers` needs `SWAIG` to be an object.** If `SWAIG` is a bare array of functions, `mcp_servers` is silently ignored and its tools never appear. Check this first when MCP tools are missing.

  ```yaml
  # mcp_servers has nowhere to live, so it's dropped
  SWAIG:
    - function: getWeather
      web_hook_url: https://myapp.com/swaig

  # mcp_servers is read
  SWAIG:
    functions:
      - function: getWeather
        web_hook_url: https://myapp.com/swaig
    mcp_servers:
      - url: https://mcp.example.com/tools
  ```

- **MCP discovery runs once per session, before the greeting.** A server that comes up later in the call isn't picked up. A server that advertises neither `tools` nor `resources` in its capabilities handshake is skipped. The SDK equivalent is at `https://signalwire.com/docs/server-sdks/guides/mcp-gateway`.

## Next Steps

- [AI Agent SDK Basics](ai-agent-sdk-basics.md) - Python SDK fundamentals
- [AI Agent Prompting](ai-agent-prompting.md) - Best practices for prompts
- [AI Agent Deployment](ai-agent-deployment.md) - Deploy to production
- [Webhooks & Events](webhooks-events.md) - Testing and debugging
- [Voice AI](voice-ai.md) - Complete overview and examples
