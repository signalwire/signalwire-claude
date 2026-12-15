# Fabric & Relay

## Overview

SignalWire Fabric is a unified communication framework. Relay is SignalWire's JSON-RPC 2.0 protocol over one persistent WebSocket, and the Relay SDKs wrap it.

**Relay call control does not require a WebSocket.** There are two ways to reach it:

| Path | Use when |
|------|----------|
| **HTTP calling commands** — `POST /api/calling/calls` | You want to act on a call from a backend, a cron job, or a webhook handler. No connection to hold open, no SDK required. |
| **Persistent WebSocket** — the Relay SDKs | You want to *receive* real-time events (`call.received`, state changes) and hold session state. |

The WebSocket path is for consuming events. If all you need is to tell a live call to do something, use the HTTP endpoint — see [Calling Commands over HTTP](#calling-commands-over-http) below.

**No SDK for your language.** Use an SDK by default. Open one WebSocket to `wss://relay.signalwire.com`. The first message must be `signalwire.connect`. Otherwise, or if it is not sent within about 5 seconds, the socket closes with no response. Backend code uses version 2.0.0, the version the Server SDKs use, with a project ID and an API token. A connection opened with `signalwire.connect` major version 4 receives no calling events, and the service refuses `signalwire.receive`, `signalwire.unreceive`, `signalwire.provision`, `messaging.send`, and every chat and video request on it, with error `-32001` (`Invalid client version for requested API`). Version 4.0.0 is the Client protocol for Call Fabric and the browser, and it authenticates with a short-lived JWT. Never ship the API token to a browser. Docs: https://signalwire.com/docs/apis/relay/server (backend) and https://signalwire.com/docs/apis/relay/client (Call Fabric and WebRTC).

## Calling Commands over HTTP

```
POST https://{space}.signalwire.com/api/calling/calls
Content-Type: application/json

{ "command": "calling.play", "id": "<call-uuid>", "params": { ... } }
```

Docs: `/docs/apis/rest/calls/call-commands`, which states: *"All commands are sent over HTTP (no persistent WebSocket connection required) and return immediately."*

Commands return immediately. Operations that continue asynchronously deliver their results to your `status_url` webhooks rather than blocking the response.

**Three shapes of command:**

- `dial` — creates a new call.
- `update` — modifies an active call's dialplan, or cancels/completes it.
- Everything else — operates on an active call identified by `id`.

**Watch the naming.** The API is inconsistent with itself: `dial` and `update` carry no prefix, while every other command is `calling.`-prefixed.

```json
{ "command": "dial",                "params": { "from": "+15551110000", "to": "+15552220000", "url": "https://example.com/swml" } }
{ "command": "calling.play",        "id": "<call-uuid>", "params": { "url": "say:Please hold" } }
{ "command": "calling.record",      "id": "<call-uuid>", "params": { "stereo": true } }
{ "command": "calling.transfer",    "id": "<call-uuid>", "params": { "dest": "+15553330000" } }
{ "command": "calling.end",         "id": "<call-uuid>" }
```

Commands cover play (with pause/resume/stop/volume), record, collect, detect, tap, transcribe, stream, denoise, fax, refer, user events, the `ai_*` family, and the `ai_sidecar` family. Fetch the docs page for the full list and each command's params.

### Picking a path: calling commands vs the Compatibility API

Two different call-control APIs exist, and they do not mix.

| | Calling commands | Compatibility API |
|---|---|---|
| Endpoint | `POST /api/calling/calls` | `POST /api/laml/2010-04-01/Accounts/{id}/Calls` |
| Call identifier | Call UUID | Call SID |
| Create / modify | `dial` / `update` | `Create a call` / `Update a call` |
| Status | Current | Maintained for Twilio migration, closed to new features |

**Pick one and stay in it.** A call created through one API is not addressable by the other's identifiers. New work should use calling commands; the Compatibility API exists so a Twilio codebase can be ported without a rewrite.

## Key Concepts

### Call Fabric Resources

A Resource handles a call or message. An Address is how people and code reach it: a phone number, a SIP Address (SIP URI), or an alias. Each Address has exactly one handler Resource, and a Resource can have many Addresses. Deleting an Address never deletes the Resource. Deleting a Resource deletes its aliases, and a Resource still assigned as a handler can't be deleted.

1. **Subscribers**: Users of your application whose devices ring
2. **Relay Applications**: Hand calls and messages to your server over WebSocket
3. **AI Agents**: Conversational AI endpoints
4. **SWML Scripts**: SWML documents for call and message logic
5. **Call Flows**: Visual call routing
6. **Video Rooms**: Video conference spaces
7. **SIP Credentials**: Username and password for SIP devices that register and place calls
8. **SIP Gateways**: Connections from your Space to an external SIP network

A SIP Address carries calls only. It is separate from a SIP Credential and a SIP Gateway. The URI is `sip:<user>@<YOUR_SPACE>-<domain>.dapp.signalwire.com`. The user defaults to `*`, and the REST API defaults the domain to `public`. An AI Agent added in the Dashboard can't take over an existing SIP Address.

### Subscribers

Subscribers are internal account-holders in your SignalWire application - programmable identities within Call Fabric.

**Key Properties**:
- First alias is private, from the display name or the email local part (for example `/private/john-doe`)
- Can receive or initiate calls, messages, video sessions
- Registered endpoints for communication

#### Creating Subscribers (Dashboard)

1. Select **My Resources** in the left sidebar
2. Click **+ Add**
3. Select **Subscriber**
4. Fill in:
   - **Email**: Required (e.g., `alice@example.com`)
   - **Display Name**: Human-readable name
   - **Password**: Authentication password
   - **Timezone**: User's timezone
   - **Country/Region**: Geographic location
5. Save

#### Creating Subscribers (REST API)

```python
import requests
from requests.auth import HTTPBasicAuth

response = requests.post(
    f"{space_url}/api/fabric/resources/subscribers",
    auth=HTTPBasicAuth(project_id, api_token),
    json={
        "email": "alice@example.com",
        "display_name": "Alice Smith",
        "password": "secure_password",
        "time_zone": "America/New_York",
        "country": "US"
    }
)

subscriber = response.json()
print(f"Subscriber created: {subscriber['id']}")
```

#### Subscriber Addresses

Reach a Subscriber by alias, for example `/private/alice-smith` from the display name, or `/private/alice` from the email local part when there is no display name. `*.sip.signalwire.com` is the SIP Credential domain, not a Subscriber Address.

### Relay Applications

Relay Applications are your server or client apps connected to SignalWire via persistent WebSocket connection.

**Benefits**:
- Real-time event handling
- Low latency communication
- Bidirectional control
- Stateful connections

The WebSocket earns its keep when you need to *receive* events. To only send commands to a call, [the HTTP endpoint](#calling-commands-over-http) does the same job without a connection to maintain.

## Relay SDK (Python)

### Installation

```bash
pip install signalwire-sdk
# or with uv:
# uv pip install signalwire-sdk
```

### Basic Relay Application

```python
#!/usr/bin/env -S uv run
# /// script
# dependencies = ["signalwire-sdk"]
# ///

import os
from signalwire.relay import RelayClient

client = RelayClient(
    project=os.getenv('SIGNALWIRE_PROJECT_ID'),
    token=os.getenv('SIGNALWIRE_API_TOKEN'),
    contexts=['office'],
)

@client.on_call
async def handle_call(call):
    caller = call.device.get('params', {}).get('from_number')
    print(f"Incoming call from: {caller}")

    await call.answer()

    # play returns when the platform accepts it
    greeting = await call.play_tts(text='Welcome to our office!')
    await greeting.wait()

    result = await call.prompt_tts(
        'Press 1 for sales, 2 for support',
        {'digits': {'max': 1}},
    )
    collected = await result.wait()
    digits = collected.params.get('result', {}).get('params', {}).get('digits', '')

    destinations = {
        '1': '+15551111111',
        '2': '+15552222222',
    }
    if digits in destinations:
        # connect returns when accepted; wait until the bridge ends
        await call.connect(devices=[[{
            'type': 'phone',
            'params': {
                'to_number': destinations[digits],
                'from_number': caller,
            },
        }]])
        await call.wait_for(
            'calling.call.connect',
            predicate=lambda event: event.params.get('connect_state') in ('disconnected', 'failed'),
        )
        # the caller stays on the line after the other party hangs up
        await call.hangup()
    else:
        invalid = await call.play_tts(text='Invalid selection')
        await invalid.wait()
        await call.hangup()

@client.on_message
async def handle_message(message):
    print(f"Message from {message.from_number}: {message.body}")

    await client.send_message(
        to_number=message.from_number,
        from_number=message.to_number,
        body=f"You said: {message.body}",
    )

client.run()
```

### Contexts

Contexts are routing namespaces. Relay apps subscribe to specific contexts to receive events.

```python
class MyRelayApp(Consumer):
    def setup(self):
        self.project = os.getenv('SIGNALWIRE_PROJECT_ID')
        self.token = os.getenv('SIGNALWIRE_API_TOKEN')
        self.contexts = ['sales', 'support']  # Listen on multiple contexts
```

Configure phone numbers or subscribers to route to specific contexts in the Dashboard.

### Making Outbound Calls

```python
class OutboundCaller(Consumer):
    async def make_call(self):
        call = await self.client.calling.dial(
            from_number='+15551234567',
            to_number='+15559876543'
        )

        # Wait for answer
        await call.wait_for_answered()

        # Play message
        await call.play_tts(text="This is an automated call")

        # Hangup
        await call.hangup()
```

### Call Control Methods

```python
import asyncio
from signalwire.relay import RelayClient

client = RelayClient(
    project='your-project-id',
    token='your-api-token',
    contexts=['default'],
)

@client.on_call
async def handle_call(call):
    await call.answer()

    # play returns when the platform accepts it
    playback = await call.play_audio(url='https://example.com/audio.mp3')
    await playback.wait()

    greeting = await call.play_tts(text='Hello from SignalWire', gender='female')
    await greeting.wait()

    result = await call.prompt_tts(
        'Enter your PIN',
        {'digits': {'max': 4, 'digit_timeout': 10}, 'initial_timeout': 10},
    )
    collected = await result.wait()
    digits = collected.params.get('result', {}).get('params', {}).get('digits', '')
    print(f"User entered: {digits}")

    # record returns when accepted; let the caller speak, then stop and read the URL
    recording = await call.record()
    notice = await call.play_tts(text='Please say your name')
    await notice.wait()
    await asyncio.sleep(3)
    await recording.stop()
    event = await recording.wait()
    if event.params.get('state') == 'finished':
        print(f"Recording URL: {event.params['url']}")

    caller = call.device.get('params', {}).get('from_number')
    await call.connect(devices=[[{
        'type': 'phone',
        'params': {
            'to_number': '+15551234567',
            'from_number': caller,
        },
    }]])
    await call.wait_for(
        'calling.call.connect',
        predicate=lambda event: event.params.get('connect_state') in ('disconnected', 'failed'),
    )

    await call.hangup()

client.run()
```

### Event Handlers

```python
class EventHandlingApp(Consumer):
    async def on_incoming_call(self, call):
        # Register event handlers
        call.on('state_change', self.on_call_state_change)
        call.on('ended', self.on_call_ended)

        await call.answer()

    async def on_call_state_change(self, call):
        print(f"Call state: {call.state}")

    async def on_call_ended(self, call):
        print(f"Call ended. Duration: {call.duration}s")
```

## Relay SDK (JavaScript/Node.js)

### Installation

```bash
npm install @signalwire/realtime-api
```

### Basic Relay Application

```javascript
const { SignalWire } = require('@signalwire/realtime-api');

async function main() {
  const client = await SignalWire({
    project: process.env.SIGNALWIRE_PROJECT_ID,
    token: process.env.SIGNALWIRE_API_TOKEN,
    topics: ['office']  // Contexts
  });

  // Handle incoming calls
  client.on('call.received', async (call) => {
    console.log(`Incoming call from: ${call.from}`);

    await call.answer();
    await call.playTTS({ text: 'Welcome to our office!' });

    const collect = await call.promptTTS({
      text: 'Press 1 for sales, 2 for support',
      digits: {
        max: 1,
        timeout: 5
      }
    });

    if (collect.digits === '1') {
      await call.connectPhone({ to: '+15551111111' });
    } else if (collect.digits === '2') {
      await call.connectPhone({ to: '+15552222222' });
    } else {
      await call.playTTS({ text: 'Invalid selection' });
      await call.hangup();
    }
  });

  // Handle incoming messages
  client.on('message.received', async (message) => {
    console.log(`Message from ${message.from}: ${message.body}`);

    await client.messaging.send({
      from: message.to,
      to: message.from,
      body: `You said: ${message.body}`
    });
  });

  await client.connect();
  console.log('Relay application connected!');
}

main();
```

### Making Outbound Calls

```javascript
async function makeCall() {
  const client = await SignalWire({ ... });

  const call = await client.voice.dialPhone({
    from: '+15551234567',
    to: '+15559876543'
  });

  await call.waitFor('answered');
  await call.playTTS({ text: 'This is an automated call' });
  await call.hangup();
}
```

## Subscriber-to-Subscriber Communication

### Scenario: Internal Office Phone System

```python
# Create subscribers for employees
employees = {
    'alice': {'extension': '101', 'phone': '+15551111111', 'alias': '/private/alice'},
    'bob': {'extension': '102', 'phone': '+15552222222', 'alias': '/private/bob'},
    'charlie': {'extension': '103', 'phone': '+15553333333', 'alias': '/private/charlie'}
}

class OfficePhone(Consumer):
    def setup(self):
        self.project = os.getenv('SIGNALWIRE_PROJECT_ID')
        self.token = os.getenv('SIGNALWIRE_API_TOKEN')
        self.contexts = ['office']

    async def on_incoming_call(self, call):
        await call.answer()

        # Ask for extension
        result = await call.prompt(
            type='digits',
            text='Please enter the extension',
            max_digits=3
        )

        extension = result.digits

        # Find employee by extension
        for name, info in employees.items():
            if info['extension'] == extension:
                await call.play_tts(text=f"Connecting you to {name}")

                # Connect to the Subscriber by its alias, not a constructed /private/{name}
                subscriber_alias = info["alias"]  # e.g. /private/alice
                await call.connect([[{"type": "fabric", "params": {"to": subscriber_alias}}]])
                return

        await call.play_tts(text="Extension not found")
        await call.hangup()
```

### Subscriber Registration (SIP)

To reach a Subscriber, use its alias (`/private/<name>`), not a `*.sip.signalwire.com` URI; that host is the SIP Credential domain. From a Relay call, pass the alias to `call.connect` as a `fabric` device.

## Advanced Patterns

### Call Queuing System

```python
from collections import deque
import asyncio

class CallQueue(Consumer):
    def __init__(self):
        super().__init__()
        self.queue = deque()
        self.available_agents = set(['/private/agent1', '/private/agent2', '/private/agent3'])  # Subscriber aliases

    async def on_incoming_call(self, call):
        await call.answer()
        await call.play_tts(text="Please hold while we connect you to an agent")

        # Add to queue
        self.queue.append(call)

        # Process queue
        await self.process_queue()

    async def process_queue(self):
        while self.queue and self.available_agents:
            call = self.queue.popleft()
            agent = self.available_agents.pop()

            # Connect to the agent by its Subscriber alias
            try:
                await call.connect([[{"type": "fabric", "params": {"to": agent}}]])
            finally:
                # Agent becomes available again when call ends
                call.on('ended', lambda: self.available_agents.add(agent))
```

### Interactive Voice Response (IVR)

```python
class IVRSystem(Consumer):
    async def on_incoming_call(self, call):
        await call.answer()

        menu_choice = await self.main_menu(call)

        if menu_choice == '1':
            await self.account_balance(call)
        elif menu_choice == '2':
            await self.transfer_to_agent(call)
        elif menu_choice == '3':
            await self.make_payment(call)
        else:
            await call.hangup()

    async def main_menu(self, call):
        result = await call.prompt(
            type='digits',
            text='Press 1 for account balance, 2 for customer service, 3 to make a payment',
            max_digits=1
        )
        return result.digits

    async def account_balance(self, call):
        # Look up balance...
        balance = 1234.56
        await call.play_tts(text=f"Your account balance is ${balance}")
        await call.hangup()

    async def transfer_to_agent(self, call):
        await call.play_tts(text="Connecting you to an agent")
        await call.connect([['+15551234567']])

    async def make_payment(self, call):
        # Collect payment info...
        await call.play_tts(text="Payment processing not available yet")
        await call.hangup()
```

### Multi-Tenant System

```python
class MultiTenant(Consumer):
    def setup(self):
        self.project = os.getenv('SIGNALWIRE_PROJECT_ID')
        self.token = os.getenv('SIGNALWIRE_API_TOKEN')
        self.contexts = ['tenant1', 'tenant2', 'tenant3']

        self.tenant_greetings = {
            'tenant1': "Welcome to Company A",
            'tenant2': "Welcome to Company B",
            'tenant3': "Welcome to Company C"
        }

    async def on_incoming_call(self, call):
        # Determine which tenant based on context
        context = call.context  # 'tenant1', 'tenant2', etc.

        greeting = self.tenant_greetings.get(context, "Welcome")

        await call.answer()
        await call.play_tts(text=greeting)
        # Continue with tenant-specific logic...
```

## Fabric Addresses

### Retrieving Fabric Address

Project administration code lists the addresses on a resource with the project API token:

```python
response = requests.get(
    f"{space_url}/api/fabric/resources/{resource_id}/addresses",
    auth=HTTPBasicAuth(project_id, api_token)
)

for addr in response.json()["data"]:
    print(f"{addr['name']}: {addr['type']}")
```

A Subscriber client lists the addresses it can reach at `GET /api/fabric/subscriber/addresses` and fetches one at `GET /api/fabric/subscriber/addresses/{id}`, with a Subscriber Access Token sent as a Bearer token. These routes reject a project API token. Those operations were previously served at `/api/fabric/addresses` and `/api/fabric/addresses/{id}`. The old paths still answer SAT requests with the same response. Pagination links on the list keep the old path. Both add `Deprecation: true` and a `Link` header naming `/api/fabric/subscriber/addresses` as the successor. No removal date is set.

A SIP address's SIP domain is the Space name, a hyphen (two hyphens in some Spaces), and the Domain's name, or `public` or `private` for the built-in Domains. That label can be at most 63 characters. `POST /api/fabric/sip_addresses` and `PATCH /api/fabric/sip_addresses/{id}` return `422` with code `domain_too_long` on `context_id` when the Domain's name makes the label longer, unless this Space already uses that SIP domain. Another Space already using it returns `domain_not_available` on `context_id`.

### RELAY event fields

- `calling.call.state`: `params.subscriber_id` is the Subscriber who placed the call from the Browser SDK or who answered it there. `params.address_id` is the Resource Address the call was placed to, and `params.subscriber_name` is the placing Subscriber's display name, or if that's empty their first name, then their email, then `Subscriber`. `address_id` and `subscriber_name` are present when a Subscriber places the call to an Address.
- `calling.call.dial`: `call.subscriber_id` is the Subscriber who answered the dialed leg in the Browser SDK, present when a Subscriber answers.
- `calling.conference`: participant events include `params.subscriber_id` (the Subscriber who placed the participant's call from the Browser SDK or answered it there). `params.address_id` and `params.subscriber_name` are on those participant events when the call was placed to an Address, and `subscriber_name` uses the same display name, first name, email, then `Subscriber` order. `params.deaf` is whether the participant can't hear the conference, present on events about a participant except `participant-call-quality`.

### Address `type` (display type)

These are values of the address `type` field, which the Dashboard calls **Display As**: how the alias appears to client applications.

- **app**: shown to clients as an application
- **room**: shown to clients as a Conference Room
- **call**: shown to clients as a call
- **subscriber**: shown to clients as a Subscriber

## Testing Relay Applications

### Local Development

```python
# Set environment variables
export SIGNALWIRE_PROJECT_ID="your-project-id"
export SIGNALWIRE_API_TOKEN="your-api-token"

# Run your Relay app
python my_relay_app.py
```

### Logging

```python
import logging

logging.basicConfig(level=logging.DEBUG)

class DebugRelayApp(Consumer):
    async def on_incoming_call(self, call):
        logging.info(f"Call from: {call.from_number}")
        # Your logic...
```

### Testing Without Phone Calls

Use the Relay SDK to make test calls programmatically:

```python
async def test_call_flow():
    client = await SignalWire({ ... })

    call = await client.voice.dialPhone({
        from: '+15551234567',
        to: '+15559876543'  # Your test number
    })

    # Verify call flow...
```

## Deployment

### Systemd Service (Linux)

```ini
# /etc/systemd/system/relay-app.service
[Unit]
Description=SignalWire Relay Application
After=network.target

[Service]
Type=simple
User=relayuser
WorkingDirectory=/opt/relay-app
Environment="SIGNALWIRE_PROJECT_ID=xxx"
Environment="SIGNALWIRE_API_TOKEN=xxx"
ExecStart=/usr/bin/python3 /opt/relay-app/app.py
Restart=always

[Install]
WantedBy=multi-user.target
```

### Docker

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["python", "relay_app.py"]
```

## Best Practices

1. **Error Handling**: Wrap call operations in try/except
2. **Reconnection**: Relay SDK auto-reconnects on disconnect
3. **Contexts**: Use contexts for multi-tenant isolation
4. **Logging**: Log all call events for debugging
5. **State Management**: Store session state in database for failover
6. **Scalability**: Run multiple Relay instances for high availability

## Subscriber Management Best Practices

### Subscriber Creation Strategy

**Key Insight:** Subscribers can be deleted immediately after use if only needed temporarily.

```python
def create_temporary_subscriber(name, duration_minutes=60):
    """Create subscriber for temporary use (e.g., support call)"""

    # Create subscriber
    response = requests.post(
        f"{space_url}/api/fabric/subscribers",
        auth=HTTPBasicAuth(project_id, api_token),
        json={
            "name": f"temp_{name}_{int(time.time())}",
            "display_name": f"Temporary - {name}",
            "password": generate_secure_password(),
            "timezone": "America/New_York"
        }
    )

    subscriber_id = response.json()['id']

    # Schedule cleanup
    schedule_cleanup(subscriber_id, duration_minutes)

    return subscriber_id

def schedule_cleanup(subscriber_id, minutes):
    """Schedule subscriber deletion"""
    def delete_subscriber():
        time.sleep(minutes * 60)
        requests.delete(
            f"{space_url}/api/fabric/subscribers/{subscriber_id}",
            auth=HTTPBasicAuth(project_id, api_token)
        )

    Thread(target=delete_subscriber, daemon=True).start()
```

### Subscriber vs. SIP Gateway

**Subscribers:**
- Internal to your SignalWire space
- User management built-in
- WebRTC registration support
- Reachable at a private alias such as `/private/john-doe`

**SIP Gateways:**
- External SIP endpoints
- For connecting to existing PBX systems
- Custom routing rules

**How SignalWire dials the gateway URI:**
- Exactly as configured, with one exception. When a call to one of your phone numbers routes to the gateway and the URI has no user part, SignalWire adds the dialed number without the leading `+`. With `sip:pbx.example.com`, a call to `+15551234567` goes to `sip:15551234567@pbx.example.com`.
- A URI with a user part is never changed, such as `sip:support@pbx.example.com`. Set a user part when the destination routes calls on it, for example by a project ID or an agent name.
- Calls that reach the gateway through a Resource SIP Address, or a dial to the gateway's Resource Address, always use the URI as configured. If that URI has no user part, the call goes out with no user part.

## Resource-Based Architecture

### Core Concept

People and code reach a Resource through an Address. SignalWire creates one alias when you create the Resource. From REST, SWML `connect`, or a client, dial that alias as the full `/<context>/<name>`. Its Resource stays fixed: delete the alias and create one with the same name and context on the new Resource.

```yaml
# Alias format
/<context>/<name>

# Examples:
/public/support-agent     # AI Agent added in the Dashboard
/private/main-ivr         # SWML script stored in your Space
/private/john-doe         # Subscriber
/private/queue-1          # Relay Application
```

### Resource Types

1. **SWML Scripts** - SWML documents for calls and messages
2. **AI Agents** - Conversational AI endpoints
3. **Call Flows** - Visual call routing
4. **Video Rooms** - Multi-party video conferences
5. **Subscribers** - Users of your application whose devices ring
6. **Relay Applications** - Your server apps over WebSocket
7. **SIP Credentials** - Username and password for SIP devices that register and place calls
8. **SIP Gateways** - Connections from your Space to an external SIP network

### Context Types

Every project has two built-in contexts, `public` and `private`, which can't be changed.

**Public Context:**
- Anyone, including unauthenticated callers, such as a call button on a website
- First alias is public for types including an AI Agent added in the Dashboard, a SWML Script served from your own URL, a Video Room, a SIP Credential, and a SIP Gateway
- The first alias of a Dashboard-added AI Agent takes audio calls only

**Private Context:**
- Only authenticated users
- First alias is private for a Subscriber, an AI Agent created with the REST API, a SWML Script stored in your Space, a Call Flow, and a Relay Application

Phone numbers are placed in the `external` context, not one you choose. A number gives two Addresses, assigned independently: a calling Address and a messaging Address, each with its own handler.

### RELAY application contexts

The `contexts` list on a Relay `Consumer` is the application context the client listens on. It is not the Address alias context (`public` / `private`) and not the `external` context SignalWire assigns to phone numbers.

```python
class MultiContextApp(Consumer):
    def setup(self):
        self.project = os.getenv('SIGNALWIRE_PROJECT_ID')
        self.token = os.getenv('SIGNALWIRE_API_TOKEN')

        # Listen on RELAY application contexts (not alias contexts)
        self.contexts = ['public', 'private', 'support', 'sales']

    async def on_incoming_call(self, call):
        context = call.context

        # Route based on context
        if context == 'public':
            await self.handle_public_call(call)
        elif context == 'private':
            await self.handle_private_call(call)
        elif context == 'support':
            await self.handle_support_call(call)
        elif context == 'sales':
            await self.handle_sales_call(call)

    async def handle_public_call(self, call):
        """Handle calls on the public RELAY application context"""
        await call.answer()
        await call.play_tts(text="Welcome to our service")
        # Route to appropriate internal context...

    async def handle_private_call(self, call):
        """Handle internal subscriber-to-subscriber calls"""
        await call.answer()
        # Internal call handling...
```

## Relay SDK v4 Patterns

### Modern Unified Client

Relay SDK v4 provides unified real-time communication across voice, video, and messaging:

```python
#!/usr/bin/env -S uv run
# /// script
# dependencies = ["signalwire"]
# ///

import os
from signalwire.realtime import Client

async def main():
    # Unified client for all communications
    client = Client(
        project=os.getenv('SIGNALWIRE_PROJECT_ID'),
        token=os.getenv('SIGNALWIRE_API_TOKEN')
    )

    # Voice events
    @client.calling.on('call.received')
    async def on_call(call):
        await call.answer()
        await call.play_tts(text="Hello from Relay v4")

    # Messaging events
    @client.messaging.on('message.received')
    async def on_message(message):
        print(f"SMS: {message.body}")

    # Video events
    @client.video.on('room.started')
    async def on_room_started(room):
        print(f"Video room {room.name} started")

    # Connect (single connection for all)
    await client.connect()

if __name__ == '__main__':
    import asyncio
    asyncio.run(main())
```

### Event-Driven Architecture

```python
from signalwire.realtime import Client

class RealtimeApp:
    def __init__(self):
        self.client = Client(
            project=os.getenv('SIGNALWIRE_PROJECT_ID'),
            token=os.getenv('SIGNALWIRE_API_TOKEN')
        )

        # Automatic reconnection built-in
        self.client.on('connection.lost', self.handle_disconnect)
        self.client.on('connection.restored', self.handle_reconnect)

    async def handle_disconnect(self):
        print("Connection lost - automatic reconnect will occur")

    async def handle_reconnect(self):
        print("Connection restored")

    async def start(self):
        await self.client.connect()
```

### Context-Based Message Routing

```python
# Route messages to different application contexts
client = Client(
    project=os.getenv('SIGNALWIRE_PROJECT_ID'),
    token=os.getenv('SIGNALWIRE_API_TOKEN'),
    contexts=['support', 'sales', 'billing']
)

@client.messaging.on('message.received')
async def route_message(message):
    # Context is determined by phone number configuration
    context = message.context

    if context == 'support':
        await handle_support_message(message)
    elif context == 'sales':
        await handle_sales_message(message)
    elif context == 'billing':
        await handle_billing_message(message)
```

## SMS Encryption Pattern

### Secure Data Collection via SMS

```python
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes
import base64

class SecureMessaging:
    def __init__(self):
        self.client = Client(
            project=os.getenv('SIGNALWIRE_PROJECT_ID'),
            token=os.getenv('SIGNALWIRE_API_TOKEN')
        )

        # Encryption key (store securely)
        self.key = os.getenv('ENCRYPTION_KEY').encode()
        self.iv = os.getenv('ENCRYPTION_IV').encode()

    def encrypt_data(self, data):
        """Encrypt sensitive data before storage"""
        cipher = AES.new(self.key, AES.MODE_CBC, self.iv)

        # Pad data to block size
        padded = data + ' ' * (16 - len(data) % 16)

        # Encrypt
        encrypted = cipher.encrypt(padded.encode())

        # Return base64 encoded
        return base64.b64encode(encrypted).decode()

    def decrypt_data(self, encrypted_data):
        """Decrypt stored data"""
        cipher = AES.new(self.key, AES.MODE_CBC, self.iv)

        # Decode and decrypt
        encrypted_bytes = base64.b64decode(encrypted_data)
        decrypted = cipher.decrypt(encrypted_bytes)

        # Remove padding
        return decrypted.decode().strip()

    async def collect_sensitive_data(self, phone_number):
        """Request sensitive info via SMS"""
        await self.client.messaging.send(
            from_number='+15551234567',
            to_number=phone_number,
            body="Please reply with your account number for verification."
        )

    async def on_message_received(self, message):
        """Handle received sensitive data"""
        sensitive_data = message.body

        # Encrypt before storing
        encrypted = self.encrypt_data(sensitive_data)

        # Store encrypted data
        database.save({
            'phone': message.from_number,
            'encrypted_data': encrypted,
            'timestamp': datetime.now()
        })

        # Confirm receipt
        await self.client.messaging.send(
            from_number=message.to_number,
            to_number=message.from_number,
            body="Information received securely. Thank you."
        )

# AI agent can decrypt when needed
async def verify_account(phone_number, provided_data):
    """SWAIG function to verify encrypted data"""
    # Retrieve encrypted data
    stored = database.get(phone_number)

    # Decrypt
    decrypted = secure_messaging.decrypt_data(stored['encrypted_data'])

    # Verify match
    if decrypted == provided_data:
        return {"verified": True}
    else:
        return {"verified": False}
```

### Metadata for Security

Store sensitive data in metadata instead of LLM context:

```yaml
# SWML with metadata storage
- ai:
    functions:
      - name: verify_customer
        purpose: "Verify customer identity"
        data_map:
          webhooks:
            - url: "https://yourserver.com/verify"
              output:
                response: "Customer verified"
                action:
                  - set_meta_data:
                      customer_id: "%{response.id}"
                      auth_token: "%{response.token}"
                      account_balance: "%{response.balance}"
```

**Benefits:**
- Sensitive data never exposed to LLM
- Accessible across all SWAIG functions
- Reduces redundant database lookups
- Better security compliance

## Advanced Relay Patterns

### Load Balancing Across Contexts

```python
import random

class LoadBalancedApp(Consumer):
    def setup(self):
        self.project = os.getenv('SIGNALWIRE_PROJECT_ID')
        self.token = os.getenv('SIGNALWIRE_API_TOKEN')

        # Multiple contexts for load distribution
        self.contexts = ['support-1', 'support-2', 'support-3']

    async def distribute_call(self, destination):
        """Distribute load across contexts"""
        context = random.choice(self.contexts)

        call = await self.client.calling.dial(
            from_number='+15551234567',
            to_number=destination,
            context=context
        )

        return call
```

### Call Queue with Subscriber Pool

```python
from collections import deque
import asyncio

class SubscriberQueue(Consumer):
    def __init__(self):
        super().__init__()
        self.call_queue = deque()
        self.available_agents = {
            'alice': True,
            'bob': True,
            'charlie': True
        }

    async def on_incoming_call(self, call):
        await call.answer()
        await call.play_tts(text="Please hold for the next available agent")

        # Add to queue
        self.call_queue.append(call)

        # Process queue
        await self.process_queue()

    async def process_queue(self):
        """Match calls with available agents"""
        while self.call_queue:
            # Find available agent
            agent = self.get_available_agent()

            if not agent:
                break  # No agents available

            # Get next call
            call = self.call_queue.popleft()

            # Mark agent busy
            self.available_agents[agent] = False

            # Connect to subscriber
            subscriber_address = f"sip:{agent}@{space_id}.sip.signalwire.com"

            try:
                await call.connect([[subscriber_address]])

                # Monitor call end
                call.on('ended', lambda: self.mark_agent_available(agent))

            except Exception as e:
                # Agent unavailable, requeue call
                self.call_queue.appendleft(call)
                self.available_agents[agent] = True

    def get_available_agent(self):
        """Find next available agent"""
        for agent, available in self.available_agents.items():
            if available:
                return agent
        return None

    def mark_agent_available(self, agent):
        """Agent finished call"""
        self.available_agents[agent] = True

        # Process waiting calls
        asyncio.create_task(self.process_queue())
```

## Production Best Practices

### State Management for Failover

```python
import redis

class StatefulRelay(Consumer):
    def __init__(self):
        super().__init__()
        # Use Redis for shared state across instances
        self.redis = redis.Redis(
            host=os.getenv('REDIS_HOST'),
            port=6379,
            decode_responses=True
        )

    async def on_incoming_call(self, call):
        call_id = call.call_id

        # Store call state
        self.redis.hset(f"call:{call_id}", mapping={
            'from': call.from_number,
            'to': call.to_number,
            'status': 'active',
            'start_time': time.time()
        })

        # Process call...

    async def on_call_ended(self, call):
        call_id = call.call_id

        # Update state
        self.redis.hset(f"call:{call_id}", 'status', 'ended')
        self.redis.hset(f"call:{call_id}", 'end_time', time.time())

        # Expire after 24 hours
        self.redis.expire(f"call:{call_id}", 86400)
```

### High Availability Setup

```python
# Run multiple Relay instances with same contexts
# Kubernetes deployment example:

# relay-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: signalwire-relay
spec:
  replicas: 3  # Multiple instances
  selector:
    matchLabels:
      app: relay
  template:
    metadata:
      labels:
        app: relay
    spec:
      containers:
      - name: relay
        image: your-relay-app:latest
        env:
        - name: SIGNALWIRE_PROJECT_ID
          valueFrom:
            secretKeyRef:
              name: signalwire-creds
              key: project-id
        - name: SIGNALWIRE_API_TOKEN
          valueFrom:
            secretKeyRef:
              name: signalwire-creds
              key: api-token
```

## Next Steps

- [Call Control](call-control.md) - Advanced call manipulation
- [Voice AI](voice-ai.md) - Add AI to Relay apps
- [Webhooks & Events](webhooks-events.md) - Alternative event handling
- [Messaging](messaging.md) - SMS encryption and secure messaging
