# Authentication & Setup

## Overview

Before using any SignalWire API or SDK, you need proper authentication credentials and project configuration.

## Required Credentials

### Project ID and API Token

Every SignalWire Space has:
- **Project ID**: Unique identifier for your project (format: `xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx`)
- **API Token**: Secret key for authentication. Treat it as an opaque string — don't parse it, match a pattern, or assume a length. New project tokens begin with `swapi_` and are 42 characters. Older tokens begin with `PT` and are 50 characters. Both authenticate the same way. `PT` tokens are not deprecated and have no end date.
- **Space Name**: Your subdomain (e.g., `mycompany` for `mycompany.signalwire.com`)

A **personal access token** authenticates you as a person (your Space role), not as a project. Its holder must be an owner or admin of that Space, and it acts only on the Space whose subdomain you call. New ones begin with `swpat_`, are 42 characters, and have no scopes. Older `pat_` tokens are 28 characters and still work. Treat either as opaque: don't pattern-match it or assume a length. A mistyped or altered token is rejected with `401`. Send one with Basic auth and an empty username: `-u ":swpat_..."`. It is accepted on `/api/space` and on the Projects and Project Tokens APIs. Docs: https://signalwire.com/docs/apis/authorization#personal-access-tokens

### Project scope and Subprojects

A Subproject's API token reaches only that Subproject. A root Project's credentials also reach its Subprojects. Listing phone numbers, Resources, or logs returns the authenticated Project's alone. A Subproject is a full Project — its own Project ID, API tokens, phone numbers, Resources, and signing key — one level deep, and a create authenticated as a Subproject returns `422 nested_subprojects_not_allowed`. Create one with `POST /api/projects`, authenticated as the root Project with a token that has the Management permission, then issue its token with `POST /api/project/tokens`, passing `subproject_id`. Balance, members, trial mode, and voice and messaging rate limits are shared across the Space. The Compatibility API calls a Project's ID its Account SID and lists Subprojects as Accounts. Docs: https://signalwire.com/docs/platform/projects

### Finding Your Credentials

1. Log in to your SignalWire Dashboard: `https://{space-name}.signalwire.com`
2. Navigate to **API** section
3. The Project ID and Space URL are on the Dashboard's **API Credentials** page. Create a token with **+ New**; an API token is only shown once, when it's created or regenerated, and can't be viewed again afterward, so copy it then.
4. **IMPORTANT**: Keep API Token secret - never expose in client-side code

## Authentication Methods

### HTTP Basic Authentication (REST APIs)

Most REST API endpoints use HTTP Basic Auth:

```bash
# Format
curl -u <PROJECT_ID>:<API_TOKEN> \
  https://{space}.signalwire.com/api/...

# Or with Authorization header
curl -H "Authorization: Basic $(echo -n 'PROJECT_ID:API_TOKEN' | base64)" \
  https://{space}.signalwire.com/api/...
```

**Python Example:**
```python
import requests
from requests.auth import HTTPBasicAuth

project_id = "xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
api_token = "swapi_0123456789ab0123456789ab0123456789ab"
space_url = "https://mycompany.signalwire.com"

response = requests.post(
    f"{space_url}/api/calling/calls",
    auth=HTTPBasicAuth(project_id, api_token),
    headers={"Content-Type": "application/json"},
    json={
        "command": "dial",
        "params": {
            "from": "sip:user@example.sip.signalwire.com",
            "to": "sip:dest@example.sip.signalwire.com",
            "url": "https://example.com/swml"
        }
    }
)
```

**Node.js Example:**
```javascript
const axios = require('axios');

const projectId = 'xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx';
const apiToken = 'swapi_0123456789ab0123456789ab0123456789ab';
const spaceUrl = 'https://mycompany.signalwire.com';

const response = await axios.post(
  `${spaceUrl}/api/calling/calls`,
  {
    command: 'dial',
    params: {
      from: 'sip:user@example.sip.signalwire.com',
      to: 'sip:dest@example.sip.signalwire.com',
      url: 'https://example.com/swml'
    }
  },
  {
    auth: {
      username: projectId,
      password: apiToken
    },
    headers: {
      'Content-Type': 'application/json'
    }
  }
);
```

**REST `dial` to an external SIP URI** accepts two more `params`:

- `transport`: `udp`, `tcp`, or `tls`. Only when `to` is an external `sip:` or `sips:` URI. SignalWire-hosted SIP addresses (`*.sip.signalwire.com`) and Fabric addresses return 422 for `transport`, as does any other destination. It must match a transport already on the URI (`sips:` means `tls`). When neither is set, SignalWire chooses from DNS (NAPTR, then SRV) and falls back to `udp`. `udp` and `tcp` send unencrypted RTP. `tls`, or no transport set, offers SRTP and accepts RTP if the destination declines it.
- `headers`: custom SIP headers on the INVITE, at most 20, or the request returns 422. Each entry is `{name, value}`. `name` is one SIP header token: letters, digits, and the symbols ! # $ % & ' * + - . ^ _ ` | ~, with no spaces. `Identity` and `X-ProjectID` are reserved in any letter case. `value` must be non-empty, must not contain CR, LF, or null, and is at most 1024 bytes.

`transport` and `headers` go inside `params`:

```json
{
  "command": "dial",
  "params": {
    "from": "sip:from-sip@example-112233445566.sip.signalwire.com",
    "to": "sip:user@pbx.example.com",
    "url": "https://example.com/swml",
    "transport": "tls",
    "headers": [{ "name": "X-Custom-Header", "value": "custom-value" }]
  }
}
```

### SDK Authentication

#### JavaScript/Node.js Realtime SDK

```javascript
const { SignalWire } = require('@signalwire/realtime-api');

const client = await SignalWire({
  project: 'xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx',
  token: 'swapi_0123456789ab0123456789ab0123456789ab'
});
```

#### Python Realtime SDK

```python
from signalwire.relay import RelayClient

client = RelayClient(
    project='xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx',
    token='swapi_0123456789ab0123456789ab0123456789ab',
    host='mycompany.signalwire.com',
    contexts=['default'],
)

@client.on_call
async def handle(call):
    await call.answer()

client.run()
```

#### Python AI Agents SDK

```python
#!/usr/bin/env -S uv run
# /// script
# dependencies = ["signalwire-sdk"]
# ///

from signalwire import AgentBase

class MyAgent(AgentBase):
    def __init__(self):
        super().__init__()
        # Authentication handled via environment variables:
        # SIGNALWIRE_PROJECT_ID
        # SIGNALWIRE_API_TOKEN

if __name__ == "__main__":
    agent = MyAgent()
    agent.run()
```

### Environment Variables

Best practice: Store credentials in environment variables, not in code.

```bash
# .env file
SIGNALWIRE_PROJECT_ID=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
SIGNALWIRE_API_TOKEN=swapi_0123456789ab0123456789ab0123456789ab
SIGNALWIRE_SPACE_URL=https://mycompany.signalwire.com
```

**Python (with python-dotenv):**
```python
import os
from dotenv import load_dotenv

load_dotenv()

project_id = os.getenv('SIGNALWIRE_PROJECT_ID')
api_token = os.getenv('SIGNALWIRE_API_TOKEN')
space_url = os.getenv('SIGNALWIRE_SPACE_URL')
```

**Node.js (with dotenv):**
```javascript
require('dotenv').config();

const projectId = process.env.SIGNALWIRE_PROJECT_ID;
const apiToken = process.env.SIGNALWIRE_API_TOKEN;
const spaceUrl = process.env.SIGNALWIRE_SPACE_URL;
```

## Video Room Tokens

Video API uses **room tokens** instead of API tokens for client-side access.

**Creating a Room Token (server-side):**
```python
import requests
from requests.auth import HTTPBasicAuth

# Server-side only - never expose API token to browser
response = requests.post(
    f"{space_url}/api/video/room_tokens",
    auth=HTTPBasicAuth(project_id, api_token),
    json={
        "room_name": "my-video-room",
        "user_name": "Alice",
        "permissions": ["room.self.audio_mute", "room.self.video_mute"]  # Guest token
    }
)

room_token = response.json()['token']
# Send this token to the browser
```

**Using Room Token (client-side JavaScript):**
```javascript
import { Video } from '@signalwire/js';

const roomSession = new Video.RoomSession({
  token: roomToken,  // Received from your server
  rootElementId: 'video-container'
});

await roomSession.join();
```

## Token Scopes

When creating API tokens in the Dashboard, you can limit scopes:
- **calling**: Voice/telephony APIs
- **numbers**: Phone number APIs
- **messaging**: SMS/MMS APIs
- **video**: Video room APIs
- **fax**: Fax APIs
- **chat**: Chat APIs

An endpoint that names more than one scope accepts a token with any one of those scopes. The Dashboard labels `calling` as Voice. Phone number lookup requires `numbers`. Domain applications require `calling`. Campaign Registry requires `messaging`. WhatsApp message templates require `messaging`. SignalWire's multi-factor authentication endpoints accept `calling`, `messaging`, or `fax`. A token without a required scope gets `401` with a plain-text `Unauthorized` body.

## Security Best Practices

1. **Never expose API tokens in client-side code** - Only Project ID and Room Tokens are safe for browsers
2. **Use environment variables** - Don't hardcode credentials
3. **Rotate tokens periodically** — [Regenerate API token](https://signalwire.com/docs/apis/rest/project-tokens/regenerate-token) replaces the value and keeps the ID, name, and scopes. Regenerating a legacy `PT` token returns a 42-character `swapi_` token. The previous value stops working immediately. [List API tokens](https://signalwire.com/docs/apis/rest/project-tokens/list-tokens) returns each token's ID and last-auth time, never the value.
4. **Use minimal scopes** - Only grant permissions your application needs
5. **Validate webhooks** - Verify webhook signatures. See [Request Signing](ai-agent-security.md#request-signing).
6. **Use HTTPS only** - All API calls must be over HTTPS

## Common Authentication Errors

### 401 Unauthorized
- **Cause**: Invalid Project ID or API Token, or a token missing the required scope. The body is plain text `Unauthorized`, not JSON.
- **Fix**: Verify credentials in Dashboard, check for typos, or create a token with the needed scope

### Invalid Space URL
- **Cause**: Using wrong space name in URL
- **Fix**: Check your Space URL in Dashboard (format: `https://{space-name}.signalwire.com`)

## Testing Authentication

Quick test to verify credentials work:

```bash
# Test authentication by listing call logs
curl -u PROJECT_ID:API_TOKEN \
  https://{space}.signalwire.com/api/calling/calls
```

Successful response = authentication works!

## MFA Implementation Patterns

### Phone-Based Two-Factor Authentication

```python
import random
import time

# MFA code storage (use Redis in production)
mfa_codes = {}

@app.route('/api/send-mfa', methods=['POST'])
def send_mfa_code():
    """Send 6-digit verification code via SMS"""

    data = request.json
    phone_number = data.get('phone')

    # Generate code
    code = str(random.randint(100000, 999999))

    # Store with expiration (5 minutes)
    mfa_codes[phone_number] = {
        'code': code,
        'expires': time.time() + 300,
        'attempts': 0
    }

    # Send via SMS
    requests.post(
        f"{space_url}/api/messaging/messages",
        auth=HTTPBasicAuth(project_id, api_token),
        json={
            "from": "+15551234567",
            "to": phone_number,
            "body": f"Your verification code is: {code}. Expires in 5 minutes."
        }
    )

    return jsonify({"status": "sent"}), 200

@app.route('/api/verify-mfa', methods=['POST'])
def verify_mfa_code():
    """Verify provided code"""

    data = request.json
    phone_number = data.get('phone')
    provided_code = data.get('code')

    # Check if code exists
    if phone_number not in mfa_codes:
        return jsonify({"error": "No code sent"}), 400

    mfa_data = mfa_codes[phone_number]

    # Check expiration
    if time.time() > mfa_data['expires']:
        del mfa_codes[phone_number]
        return jsonify({"error": "Code expired"}), 400

    # Check attempts
    if mfa_data['attempts'] >= 3:
        del mfa_codes[phone_number]
        return jsonify({"error": "Too many attempts"}), 429

    # Verify code
    if provided_code == mfa_data['code']:
        # Success - clean up
        del mfa_codes[phone_number]

        # Generate session token
        session_token = generate_session_token(phone_number)

        return jsonify({
            "verified": True,
            "session_token": session_token
        }), 200
    else:
        # Failed attempt
        mfa_data['attempts'] += 1
        return jsonify({"error": "Invalid code"}), 401
```

### Voice-Based MFA

```yaml
# SWML for voice MFA
# {mfa_code} is filled in server-side when your server generates this document
version: 1.0.0
sections:
  main:
    - answer: {}
    - play:
        # Digits are spoken individually by the TTS engine
        url: "say:Your verification code is {mfa_code}"
    - play:
        url: "say:I repeat, your code is {mfa_code}"
    - hangup: {}
```

### AI Agent MFA Integration

```yaml
# AI agent that verifies identity
- ai:
    prompt:
      text: |
        You are a security verification agent.

        Steps:
        1. Ask the caller to provide their 4-digit PIN
        2. Call verify_pin function with the PIN
        3. If verified, greet them by name and proceed
        4. If not verified, ask them to try again (max 3 attempts)
        5. After 3 failed attempts, disconnect the call

    SWAIG:
      functions:
        - function: verify_pin
          description: "Verify caller's PIN"
          parameters:
            type: object
            properties:
              pin:
                type: string
                description: "4-digit PIN code"
          data_map:
            webhooks:
              - url: "https://yourserver.com/verify-pin"
                method: POST
                output:
                  # Don't tell AI sensitive data - use metadata.
                  # %{...} references fields from the webhook's JSON response.
                  response: "Verification result: %{verified}"
                  action:
                    - set_meta_data:
                        verified: "%{verified}"
                        customer_id: "%{customer_id}"
                        customer_name: "%{customer_name}"
```

## Metadata for Security (Sensitive Data)

### Keep Sensitive Data Out of LLM

```yaml
# SWAIG function with metadata storage
SWAIG:
  functions:
    - function: verify_customer
      description: "Verify customer identity"
      data_map:
        webhooks:
          - url: "https://yourserver.com/verify"
            method: POST
            output:
              # AI only sees this response
              response: "Customer verified successfully"

              # Sensitive data goes to metadata (not visible to LLM).
              # %{...} references fields from the webhook's JSON response.
              action:
                - set_meta_data:
                    customer_id: "%{id}"
                    account_balance: "%{balance}"
                    credit_card_last4: "%{card_last4}"
                    ssn_last4: "%{ssn_last4}"
                    auth_token: "%{token}"
```

### Accessing Metadata in Functions

```python
@app.route('/swaig/check-balance', methods=['POST'])
def check_balance():
    """Access metadata without exposing to LLM"""

    data = request.json
    metadata = data.get('metadata', {})

    # Retrieve sensitive data from metadata
    account_balance = metadata.get('account_balance')
    customer_id = metadata.get('customer_id')

    # Return response without exposing data
    return jsonify({
        "response": f"Your current balance is ${account_balance}"
    })
```

## Data Protection Patterns

### Payment Data Handling

```yaml
# Collect payment info securely
- ai:
    prompt:
      text: |
        Collect payment amount and confirm customer information.
        Then use collect_payment function.

    SWAIG:
      functions:
        - function: collect_payment
          description: "Securely collect credit card information"
          data_map:
            webhooks:
              - url: "https://yourserver.com/process-payment"
                method: POST

# Payment info bypasses LLM completely
- pay:
    charge_amount: "25.00"
    payment_method: credit-card
    payment_connector_url: "https://yourserver.com/payment-processor"
```

**Security Benefits:**
- Payment info never exposed to LLM
- DTMF input required for card numbers
- HTTPS-only connections enforced
- Adaptable to any payment processor

### Encryption for Stored Data

```python
from cryptography.fernet import Fernet

class SecureStorage:
    def __init__(self):
        # Load encryption key from environment
        self.key = os.getenv('ENCRYPTION_KEY').encode()
        self.cipher = Fernet(self.key)

    def encrypt(self, data):
        """Encrypt sensitive data before storage"""
        if isinstance(data, str):
            data = data.encode()
        return self.cipher.encrypt(data).decode()

    def decrypt(self, encrypted_data):
        """Decrypt stored data"""
        if isinstance(encrypted_data, str):
            encrypted_data = encrypted_data.encode()
        return self.cipher.decrypt(encrypted_data).decode()

# Usage in SWAIG function
storage = SecureStorage()

@app.route('/swaig/store-sensitive', methods=['POST'])
def store_sensitive_data():
    data = request.json
    args = data.get('argument', {})

    sensitive_value = args.get('sensitive_data')

    # Encrypt before storing
    encrypted = storage.encrypt(sensitive_value)

    database.save({
        'customer_id': args.get('customer_id'),
        'encrypted_data': encrypted
    })

    return jsonify({
        "response": "Information stored securely"
    })
```

## Token Management for Video Rooms

### Secure Token Generation

```python
import hashlib
import time

class VideoTokenManager:
    def __init__(self):
        self.token_cache = {}

    def generate_token(self, room_name, user_name, is_moderator=False):
        """Generate video room token with caching"""

        # Check cache
        cache_key = f"{room_name}:{user_name}:{is_moderator}"
        cached = self.token_cache.get(cache_key)

        if cached and cached['expires'] > time.time():
            return cached['token']

        # Generate new token
        response = requests.post(
            f"{space_url}/api/video/room_tokens",
            auth=HTTPBasicAuth(project_id, api_token),
            json={
                "room_name": room_name,
                "user_name": user_name,
                "mod_permissions": is_moderator,
                "permissions": [] if is_moderator else [
                    "room.self.audio_mute",
                    "room.self.video_mute",
                    "room.self.audio_unmute",
                    "room.self.video_unmute"
                ]
            }
        )

        if response.status_code == 200:
            token = response.json()['token']

            # Cache for 1 hour
            self.token_cache[cache_key] = {
                'token': token,
                'expires': time.time() + 3600
            }

            return token

        return None

# Usage
token_manager = VideoTokenManager()

@app.route('/api/join-video', methods=['POST'])
def join_video():
    data = request.json

    token = token_manager.generate_token(
        room_name=data.get('room'),
        user_name=data.get('name'),
        is_moderator=data.get('is_moderator', False)
    )

    if token:
        return jsonify({"token": token})
    else:
        return jsonify({"error": "Token generation failed"}), 500
```

## Next Steps

Once authenticated, proceed to:
- [Outbound Calling](outbound-calling.md) - Make your first call
- [Inbound Call Handling](inbound-call-handling.md) - Receive calls with SWML
- [Video](video.md) - Create video rooms with secure token management
- [Messaging](messaging.md) - Send SMS/MMS with MFA
