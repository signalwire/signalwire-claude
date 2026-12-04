# SignalWire Platform Integration Reference

Guide to connecting your AI Agent to the SignalWire platform for phone calls, WebRTC, and the Fabric API.

## Overview

SignalWire AI Agents can be reached via:
1. **Phone calls** - Traditional PSTN calling
2. **SIP** - VoIP connections
3. **WebRTC** - Browser-based voice/video

All methods require registering your agent with SignalWire's Fabric platform.

## Prerequisites

### SignalWire Account

1. Create account at [signalwire.com](https://signalwire.com)
2. Get credentials from your Space settings:
   - Space Name (e.g., `myspace.signalwire.com`)
   - Project ID
   - API Token

### Environment Setup

```bash
export SIGNALWIRE_SPACE_NAME="myspace"
export SIGNALWIRE_PROJECT_ID="xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
export SIGNALWIRE_TOKEN="swapi_0123456789ab0123456789ab0123456789ab"
# New project tokens begin with swapi_. Older PT tokens still work. Treat the value as opaque.
```

## Fabric API Integration

The Fabric API lets you create "addresses" that route calls to your agent.

### Creating an External SWML Handler

An external SWML handler tells SignalWire where to fetch your agent's SWML:

```bash
# Create handler via API
curl -X POST "https://${SIGNALWIRE_SPACE_NAME}.signalwire.com/api/fabric/resources/external_swml_handler" \
  -u "${SIGNALWIRE_PROJECT_ID}:${SIGNALWIRE_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "My AI Agent",
    "request_url": "https://your-agent.com/agent",
    "request_method": "POST"
  }'
```

Response:
```json
{
    "id": "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx",
    "name": "My AI Agent",
    "request_url": "https://your-agent.com/agent",
    "request_method": "POST"
}
```

### Creating a Subscriber

Create a Subscriber with `POST /api/fabric/resources/subscribers`. `email` is required. The response has no `address` field; the first alias is private and comes from the display name, or from the email local part when there is none, so `john.doe@example.com` is reachable at `/private/john-doe`.

```bash
curl -X POST "https://${SIGNALWIRE_SPACE_NAME}.signalwire.com/api/fabric/resources/subscribers" \
  -u "${SIGNALWIRE_PROJECT_ID}:${SIGNALWIRE_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "john.doe@example.com"
  }'
```

With no `display_name` in the request, the Resource name is the email local part and `subscriber.display_name` is `null`. The sample below shows the documented response fields.

```json
{
    "id": "d369a402-7b43-4512-8735-9d5e1f387814",
    "project_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
    "display_name": "john.doe",
    "type": "subscriber",
    "created_at": "2024-05-06T12:20:00Z",
    "updated_at": "2024-05-06T12:20:00Z",
    "subscriber": {
        "id": "7c2e91af-3b14-4d6a-9e08-21f4c8a95b70",
        "email": "john.doe@example.com",
        "first_name": null,
        "last_name": null,
        "display_name": null,
        "job_title": null,
        "time_zone": "GMT",
        "country": null,
        "company_name": null
    }
}
```

Use the top-level `id` for follow-up calls.

### Using Basic Auth with Fabric

If your agent requires authentication, include credentials in the URL:

```bash
curl -X POST "https://${SIGNALWIRE_SPACE_NAME}.signalwire.com/api/fabric/resources/external_swml_handler" \
  -u "${SIGNALWIRE_PROJECT_ID}:${SIGNALWIRE_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Secure Agent",
    "request_url": "https://username:password@your-agent.com/agent",
    "request_method": "POST"
  }'
```

## WebRTC Integration

### Subscriber Tokens

Create Subscriber token (`POST /api/fabric/subscribers/tokens`) returns a Subscriber Access Token for the Subscriber whose email matches `reference`, ignoring case — pass the email, because neither the Subscriber resource `id` nor the inner `subscriber.id` matches. If no Subscriber has that email, SignalWire creates one with `reference` as its email and returns a token for it; any string is accepted, so a typo creates an extra Subscriber, and each new Subscriber carries a monthly charge. Tokens expire after two hours by default. For temporary access limited to selected resource addresses, use Create Subscriber guest token (`POST /api/fabric/guests/tokens`).

```bash
# Create Subscriber token
curl -X POST "https://${SIGNALWIRE_SPACE_NAME}.signalwire.com/api/fabric/subscribers/tokens" \
  -u "${SIGNALWIRE_PROJECT_ID}:${SIGNALWIRE_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "reference": "user@example.com"
  }'
```

Response:
```json
{
    "subscriber_id": "32d94154-9297-418c-9a85-4a69e0c67c30",
    "token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJSUzI1NiJ9...",
    "refresh_token": "eyJhbGciOiJkaXIiLCJlbmMiOiJBMjU2R0NNIiwidHlwIjoiUmVmcmVzaC..."
}
```

### Browser Client

Use the SignalWire JavaScript SDK to connect:

```html
<!DOCTYPE html>
<html>
<head>
    <title>AI Agent Call</title>
    <script src="https://cdn.signalwire.com/libs/swrtc/2.0.0/signalwire.min.js"></script>
</head>
<body>
    <button id="call">Call Agent</button>
    <button id="hangup" disabled>Hang Up</button>

    <script>
        const SUBSCRIBER_TOKEN = 'YOUR_SUBSCRIBER_TOKEN';
        const AGENT_ADDRESS = '/public/support'; // a public alias of the Resource you want the guest to dial. An external SWML handler already has a public alias when it is created

        let client = null;
        let call = null;

        document.getElementById('call').onclick = async () => {
            // Connect to SignalWire
            client = await SignalWire.SignalWire({
                token: SUBSCRIBER_TOKEN
            });

            // Dial the agent
            call = await client.dial({
                to: AGENT_ADDRESS,
                nodeId: null  // Let SignalWire choose
            });

            // Handle call events
            call.on('destroy', () => {
                document.getElementById('call').disabled = false;
                document.getElementById('hangup').disabled = true;
            });

            document.getElementById('call').disabled = true;
            document.getElementById('hangup').disabled = false;
        };

        document.getElementById('hangup').onclick = () => {
            if (call) call.hangup();
        };
    </script>
</body>
</html>
```

### Complete WebRTC Agent Example

```python
#!/usr/bin/env python3
"""Agent with WebRTC web interface."""

from signalwire import AgentBase, AgentServer
from pathlib import Path
import os

class WebAgent(AgentBase):
    def __init__(self):
        super().__init__(name="web-agent")
        self.add_language("English", "en-US", "rime.spore")
        self.prompt_add_section(
            "Role",
            "You are a helpful AI assistant accessible via web browser."
        )

if __name__ == "__main__":
    # Server setup
    server = AgentServer(
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "3000"))
    )

    # Register agent
    server.register(WebAgent(), "/agent")

    # Serve web UI
    web_dir = Path(__file__).parent / "web"
    server.serve_static_files(str(web_dir))

    print("Agent: http://localhost:3000/agent")
    print("Web UI: http://localhost:3000/")
    server.run()
```

## Phone Number Integration

### Purchasing a Number

```bash
# Search available numbers. The query parameter is areacode.
curl "https://${SIGNALWIRE_SPACE_NAME}.signalwire.com/api/relay/rest/phone_numbers/search?areacode=206" \
  -u "${SIGNALWIRE_PROJECT_ID}:${SIGNALWIRE_TOKEN}"

# Purchase a number
curl -X POST "https://${SIGNALWIRE_SPACE_NAME}.signalwire.com/api/relay/rest/phone_numbers" \
  -u "${SIGNALWIRE_PROJECT_ID}:${SIGNALWIRE_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{"number": "+12065551234"}'
```

Python and TypeScript Server SDKs pass the same parameter name. `RestClient()` reads `SIGNALWIRE_PROJECT_ID`, `SIGNALWIRE_API_TOKEN`, and `SIGNALWIRE_SPACE` (the full hostname, such as `myspace.signalwire.com`). `AIChatClient` reads `SIGNALWIRE_SPACE` as that hostname or as the bare space name. `RelayClient` connects to `relay.signalwire.com` by default. It takes its host from the `host` argument, then `SIGNALWIRE_RELAY_HOST`, then `SIGNALWIRE_SPACE`. Set `SIGNALWIRE_RELAY_HOST=relay.signalwire.com` in any environment that sets `SIGNALWIRE_SPACE`. `SIGNALWIRE_SPACE_NAME` is the bare name for CLI and dashboard links. No client reads it. The env files `sw-agent-init` and `sw-agent-dokku` generate set `SIGNALWIRE_RELAY_HOST` to `relay.signalwire.com` and `SIGNALWIRE_SPACE` to the hostname.

```python
from signalwire.rest import RestClient

client = RestClient()  # SIGNALWIRE_PROJECT_ID, SIGNALWIRE_API_TOKEN, SIGNALWIRE_SPACE
available = client.phone_numbers.search(areacode="512")
```

```typescript
import { RestClient } from '@signalwire/sdk';

const client = new RestClient(); // SIGNALWIRE_PROJECT_ID, SIGNALWIRE_API_TOKEN, SIGNALWIRE_SPACE
const available = await client.phoneNumbers.search({ areacode: '512' });
```

### Routing to Your Agent

Configure the number to point to your agent's address:

1. Go to SignalWire Dashboard > Phone Numbers
2. Select your number
3. Set "Handle Calls Using" to "A SWML Script"
4. Set "When a call comes in" to your agent's Fabric address

Or via API:

```bash
curl -X PUT "https://${SIGNALWIRE_SPACE_NAME}.signalwire.com/api/relay/rest/phone_numbers/NUMBER_ID" \
  -u "${SIGNALWIRE_PROJECT_ID}:${SIGNALWIRE_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "call_handler": "swml_app",
    "call_request_url": "https://your-agent.com/agent"
  }'
```

## SIP Integration

### SIP Endpoint

Create a SIP endpoint to receive calls from your PBX:

```bash
curl -X POST "https://${SIGNALWIRE_SPACE_NAME}.signalwire.com/api/relay/rest/endpoints/sip" \
  -u "${SIGNALWIRE_PROJECT_ID}:${SIGNALWIRE_TOKEN}" \
  -H "Content-Type: application/json" \
  -d '{
    "username": "ai-agent",
    "password": "secure-password",
    "caller_id": "+12065551234"
  }'
```

Route the SIP endpoint to your agent similarly to phone numbers.

### From header on outbound calls

A softphone, phone, or PBX must place outbound calls from your SIP Credential's (SIP endpoint) address, `username@your-space.sip.signalwire.com`, in the `From` header. SignalWire identifies the credential from that header, so any other `From` fails before the call starts and no call log is created.

| `From` header sent | Result | Fix |
|--------------------|--------|-----|
| Your device's IP address or hostname | `404 Domain unavailable` | Set the device's From domain to your SIP Credential domain. |
| `anonymous@anonymous.invalid` | `404 Domain unavailable` | Turn off caller ID blocking (anonymous calling) on the device. |
| A phone number instead of your username | `407 Proxy Authentication Required` on every attempt | Set the device's From user to your SIP Credential username. |

The `From` header doesn't set caller ID on calls to phone numbers. On those calls, set **Send As** (`send_as`) on the SIP credential, and leave caller ID blocking off. **Caller ID** (`caller_id`) is for CNAM or SIP-to-SIP From.

## Complete Integration Example

This example creates a full deployment with phone + WebRTC:

```python
#!/usr/bin/env python3
"""
Full SignalWire integration example.

Prerequisites:
1. SignalWire account with credentials in environment
2. ngrok or public URL for your agent
3. Phone number purchased (optional, for PSTN)
"""

from signalwire import AgentBase, AgentServer
from signalwire import FunctionResult
from pathlib import Path
import os
import requests

# Environment
SPACE = os.environ["SIGNALWIRE_SPACE_NAME"]
PROJECT = os.environ["SIGNALWIRE_PROJECT_ID"]
TOKEN = os.environ["SIGNALWIRE_TOKEN"]
AGENT_URL = os.environ["SWML_PROXY_URL_BASE"]


class CustomerAgent(AgentBase):
    """Production-ready customer service agent."""

    def __init__(self):
        super().__init__(
            name="customer-agent",
            basic_auth=(
                os.getenv("SWML_BASIC_AUTH_USER", "agent"),
                os.getenv("SWML_BASIC_AUTH_PASSWORD", "secret")
            )
        )

        self.add_language("English", "en-US", "rime.spore")

        self.prompt_add_section(
            "Role",
            "You are a helpful customer service agent for Acme Corp."
        )

        # Enable debugging in development
        if os.getenv("DEBUG_WEBHOOK_URL"):
            self.set_params({
                "debug_webhook_url": os.environ["DEBUG_WEBHOOK_URL"],
                "debug_webhook_level": int(os.getenv("DEBUG_WEBHOOK_LEVEL", "1"))
            })

    @AgentBase.tool(
        name="end_call",
        description="End the call politely",
        parameters={}
    )
    def end_call(self, args, raw_data):
        return FunctionResult(
            "Thank you for calling Acme Corp! Goodbye!",
            post_process=True
        ).add_action("hangup", {})


def setup_signalwire():
    """Register agent with SignalWire Fabric."""
    auth = (PROJECT, TOKEN)
    base = f"https://{SPACE}.signalwire.com/api/fabric"

    # Build URL with auth if needed
    user = os.getenv("SWML_BASIC_AUTH_USER")
    password = os.getenv("SWML_BASIC_AUTH_PASSWORD")
    if user and password:
        url_parts = AGENT_URL.replace("https://", "").replace("http://", "")
        request_url = f"https://{user}:{password}@{url_parts}/agent"
    else:
        request_url = f"{AGENT_URL}/agent"

    # Create external SWML handler
    handler_resp = requests.post(
        f"{base}/resources/external_swml_handler",
        auth=auth,
        json={
            "name": "Customer Service Agent",
            "request_url": request_url,
            "request_method": "POST"
        }
    )
    handler = handler_resp.json()
    print(f"Created handler: {handler['id']}")

    # Create subscriber/address
    sub_resp = requests.post(
        f"{base}/subscribers",
        auth=auth,
        json={
            "name": "customer-agent",
            "email": "customer-agent@example.com",
            "external_swml_handler": {"id": handler["id"]}
        }
    )
    subscriber = sub_resp.json()
    print(f"Agent address: {subscriber['address']}")

    # Subscriber token for the browser client. reference is the subscriber's
    # email; an unknown email creates a Subscriber, and the token expires
    # after two hours by default.
    token_resp = requests.post(
        f"{base}/subscribers/tokens",
        auth=auth,
        json={"reference": "user@example.com"}
    )
    subscriber_token = token_resp.json()
    print(f"Subscriber token: {subscriber_token['token'][:50]}...")

    return subscriber["address"], subscriber_token["token"]


if __name__ == "__main__":
    # Setup SignalWire integration
    address, token = setup_signalwire()

    # Create server
    server = AgentServer(
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "3000"))
    )

    # Register agent
    server.register(CustomerAgent(), "/agent")

    # Serve web UI if present
    web_dir = Path(__file__).parent / "web"
    if web_dir.exists():
        server.serve_static_files(str(web_dir))

    print(f"\nAgent running!")
    print(f"SWML endpoint: {AGENT_URL}/agent")
    print(f"SignalWire address: {address}")
    print(f"Web UI: http://localhost:{os.getenv('PORT', '3000')}/")

    server.run()
```

## Troubleshooting

### Agent Not Receiving Calls

1. Verify `SWML_PROXY_URL_BASE` is publicly accessible
2. Check SignalWire handler points to correct URL
3. Test URL manually: `curl -X POST https://your-url/agent`
4. Check SignalWire dashboard for error logs

### WebRTC Not Connecting

1. Verify the Subscriber token is valid and not expired
2. Check browser console for errors
3. Ensure HTTPS is used (required for WebRTC)
4. Verify agent address is correct

### Authentication Errors

1. Check credentials are properly URL-encoded
2. Verify `SWML_BASIC_AUTH_*` matches agent configuration
3. Test with curl: `curl -u user:pass https://your-url/agent`

## Security Best Practices

1. **Always use HTTPS** in production
2. **Enable Basic Auth** for production agents
3. **Rotate tokens** regularly
4. **Use environment variables** for credentials
5. **Subscriber tokens expire after two hours by default**; set `expire_at` (unix time) for a different expiry
6. **Monitor debug webhooks** for suspicious activity
