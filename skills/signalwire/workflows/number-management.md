# Number Management

## Overview

Provision, configure, and manage phone numbers for voice calls, SMS/MMS, and fax using SignalWire's REST API or Dashboard.

A phone number can only be assigned to Resources in its own Project, and moves to another Project in the same Space through the Compatibility API's Update incoming phone number by setting `AccountSid` to the destination Project ID; the API rejects the move while a port-in is in progress, and the Dashboard also blocks it while an E911 address is assigned. See [Projects and Subprojects](https://signalwire.com/docs/platform/projects).

## Searching for Available Numbers

### Search by Area Code

```
GET https://{space}.signalwire.com/api/relay/rest/phone_numbers/search?areacode={code}
```

#### Python Example

```python
#!/usr/bin/env -S uv run
# /// script
# dependencies = ["requests"]
# ///

import os
import requests
from requests.auth import HTTPBasicAuth

project_id = os.getenv('SIGNALWIRE_PROJECT_ID')
api_token = os.getenv('SIGNALWIRE_API_TOKEN')
space_url = os.getenv('SIGNALWIRE_SPACE_URL')

# Search for numbers in 555 area code
response = requests.get(
    f"{space_url}/api/relay/rest/phone_numbers/search",
    auth=HTTPBasicAuth(project_id, api_token),
    params={
        "areacode": "555",
        "limit": 10
    }
)

if response.status_code == 200:
    numbers = response.json()
    for number in numbers:
        print(f"Available: {number['phone_number']}")
        print(f"  Capabilities: Voice={number.get('voice')}, SMS={number.get('sms')}")
else:
    print(f"Error: {response.status_code}")
```

### Search by City/State

```python
response = requests.get(
    f"{space_url}/api/relay/rest/phone_numbers/search",
    auth=HTTPBasicAuth(project_id, api_token),
    params={
        "city": "New York",
        "state": "NY",
        "limit": 10
    }
)
```

### Search Toll-Free Numbers

```python
response = requests.get(
    f"{space_url}/api/relay/rest/phone_numbers/search",
    auth=HTTPBasicAuth(project_id, api_token),
    params={
        "toll_free": True,
        "limit": 10
    }
)
```

### Search Parameters

- **areacode**: 3-digit area code
- **city**: City name
- **state**: 2-letter state code (US)
- **country**: 2-letter country code (default: US)
- **toll_free**: `true` for toll-free numbers
- **contains**: Pattern to match in number (e.g., "1234")
- **limit**: Max results (default: 10)

## Purchasing Numbers

### Via REST API

```
POST https://{space}.signalwire.com/api/relay/rest/phone_numbers
```

#### Python Example

```python
# First, search for available numbers
search_response = requests.get(
    f"{space_url}/api/relay/rest/phone_numbers/search",
    auth=HTTPBasicAuth(project_id, api_token),
    params={"areacode": "555", "limit": 1}
)

available_number = search_response.json()[0]['phone_number']

# Purchase the number
purchase_response = requests.post(
    f"{space_url}/api/relay/rest/phone_numbers",
    auth=HTTPBasicAuth(project_id, api_token),
    headers={"Content-Type": "application/json"},
    json={
        "phone_number": available_number,
        "friendly_name": "My Business Line"
    }
)

if purchase_response.status_code == 201:
    number = purchase_response.json()
    print(f"Purchased: {number['phone_number']}")
    print(f"Number SID: {number['sid']}")
else:
    print(f"Error: {purchase_response.status_code}")
    print(purchase_response.text)
```

#### Node.js Example

```javascript
const axios = require('axios');

const projectId = process.env.SIGNALWIRE_PROJECT_ID;
const apiToken = process.env.SIGNALWIRE_API_TOKEN;
const spaceUrl = process.env.SIGNALWIRE_SPACE_URL;

async function purchaseNumber() {
  // Search for numbers
  const searchResponse = await axios.get(
    `${spaceUrl}/api/relay/rest/phone_numbers/search`,
    {
      auth: { username: projectId, password: apiToken },
      params: { areacode: '555', limit: 1 }
    }
  );

  const availableNumber = searchResponse.data[0].phone_number;

  // Purchase
  const purchaseResponse = await axios.post(
    `${spaceUrl}/api/relay/rest/phone_numbers`,
    {
      phone_number: availableNumber,
      friendly_name: 'My Business Line'
    },
    {
      auth: { username: projectId, password: apiToken },
      headers: { 'Content-Type': 'application/json' }
    }
  );

  console.log(`Purchased: ${purchaseResponse.data.phone_number}`);
}

purchaseNumber();
```

### Via Dashboard

1. Go to **Phone Numbers** section
2. Click **Buy a Number**
3. Search by area code, city, or pattern
4. Select number
5. Click **Buy**

## Configuring Numbers

### Voice Configuration

Configure what happens when someone calls your number.

#### Via REST API

```python
response = requests.put(
    f"{space_url}/api/relay/rest/phone_numbers/{number_sid}",
    auth=HTTPBasicAuth(project_id, api_token),
    json={
        "voice_url": "https://example.com/swml",
        "voice_method": "GET",
        "voice_fallback_url": "https://example.com/fallback",
        "status_callback": "https://example.com/call-status"
    }
)
```

#### Configuration Parameters

- **voice_url**: SWML endpoint for incoming calls
- **voice_method**: HTTP method (`GET` or `POST`)
- **voice_fallback_url**: Backup URL if primary fails
- **status_callback**: Webhook for call status updates

#### Via Dashboard

1. Go to **Phone Numbers**
2. Select your number
3. Under **Voice Settings**:
   - Set **When a call comes in**: URL or Relay context
   - Set **Method**: GET or POST
4. Save

### Messaging Configuration

Configure SMS/MMS handling.

#### Via REST API

```python
response = requests.put(
    f"{space_url}/api/relay/rest/phone_numbers/{number_sid}",
    auth=HTTPBasicAuth(project_id, api_token),
    json={
        "sms_url": "https://example.com/incoming-sms",
        "sms_method": "POST",
        "sms_fallback_url": "https://example.com/sms-fallback"
    }
)
```

#### Configuration Parameters

- **sms_url**: Webhook for incoming messages
- **sms_method**: HTTP method (`GET` or `POST`)
- **sms_fallback_url**: Backup URL if primary fails

#### Via Dashboard

1. Go to **Phone Numbers**
2. Select your number
3. Under **Messaging Settings**:
   - Set **When a message comes in**: Webhook URL
4. Save

### Relay Context Configuration

Route calls/messages to Relay application contexts:

```python
response = requests.put(
    f"{space_url}/api/relay/rest/phone_numbers/{number_sid}",
    auth=HTTPBasicAuth(project_id, api_token),
    json={
        "relay_context": "office",  # Your Relay app context
        "relay_application": "main_ivr"
    }
)
```

Your Relay application listening on context "office" will receive events.

## Listing Numbers

### Get All Numbers

```python
response = requests.get(
    f"{space_url}/api/relay/rest/phone_numbers",
    auth=HTTPBasicAuth(project_id, api_token)
)

numbers = response.json()
for number in numbers:
    print(f"Number: {number['phone_number']}")
    print(f"  Name: {number.get('friendly_name')}")
    print(f"  Voice URL: {number.get('voice_url')}")
    print(f"  SMS URL: {number.get('sms_url')}")
```

### Get Specific Number

```python
response = requests.get(
    f"{space_url}/api/relay/rest/phone_numbers/{number_sid}",
    auth=HTTPBasicAuth(project_id, api_token)
)

number = response.json()
print(f"Number: {number['phone_number']}")
print(f"Capabilities: {number['capabilities']}")
```

## Updating Number Configuration

### Full Update Example

```python
def configure_business_number(number_sid):
    """Configure a number for business use"""

    config = {
        "name": "Main Business Line",

        # Voice configuration. call_request_* applies when call_handler is laml_webhooks.
        "call_handler": "laml_webhooks",
        "call_request_url": "https://api.example.com/swml/main-menu",
        "call_request_method": "GET",
        "call_fallback_url": "https://api.example.com/swml/fallback",
        "call_status_callback_url": "https://api.example.com/webhooks/call-status",

        # Messaging configuration. message_request_* applies when message_handler is laml_webhooks.
        "message_handler": "laml_webhooks",
        "message_request_url": "https://api.example.com/webhooks/incoming-sms",
        "message_request_method": "POST",
        "message_fallback_url": "https://api.example.com/webhooks/sms-fallback"
    }

    response = requests.put(
        f"{space_url}/api/relay/rest/phone_numbers/{number_sid}",
        auth=HTTPBasicAuth(project_id, api_token),
        json=config
    )

    if response.status_code == 200:
        print("Number configured successfully")
    else:
        print(f"Error: {response.status_code}")
        print(response.text)
```

## Releasing Numbers

### Via REST API

```python
response = requests.delete(
    f"{space_url}/api/relay/rest/phone_numbers/{number_sid}",
    auth=HTTPBasicAuth(project_id, api_token)
)

if response.status_code == 204:
    print("Number released successfully")
else:
    print(f"Error: {response.status_code}")
```

**WARNING**: Released numbers cannot be recovered. They return to the available pool.

### Via Dashboard

1. Go to **Phone Numbers**
2. Select number
3. Click **Release Number**
4. Confirm

## Emergency Services (E911)

### Registering E911 Address

Required for voice-capable numbers in the US.

```python
# Create an emergency address. `label` is the caller name the dispatcher sees.
address_response = requests.post(
    f"{space_url}/api/relay/rest/addresses",
    auth=HTTPBasicAuth(project_id, api_token),
    json={
        "label": "Acme Corp",
        "first_name": "Acme",
        "last_name": "Corp",
        "street_number": "123",
        "street_name": "Main St",
        "city": "New York",
        "state": "NY",
        "postal_code": "10001",
        "country": "US",
        "emergency_enabled": True
    }
)

address_id = address_response.json()["id"]

# Assign it to the number
requests.post(
    f"{space_url}/api/relay/rest/phone_numbers/{number_sid}/e911_address",
    auth=HTTPBasicAuth(project_id, api_token),
    json={"e911_address_id": address_id}
)
```

**IMPORTANT**: `e911_status` starts as `pending` and becomes `active` once the carrier confirms, typically within a few minutes. `failed` is set only after a number has been `pending` for 2 hours. The platform keeps checking a `failed` number for 7 days and moves it to `active` if the carrier confirms, so polling code should allow 2 hours and not treat `failed` as final. Check the address if it reads `failed`. Status changes do not send a webhook.

## Caller ID

### Setting Caller ID Name (CNAM)

```python
response = requests.post(
    f"{space_url}/api/relay/rest/phone_numbers/{number_sid}/cnam",
    auth=HTTPBasicAuth(project_id, api_token),
    json={
        "name": "Acme Support"
    }
)
```

**Note**: A new name is reviewed before callers see it. The response's `status` starts as `pending` and moves to `approved`, `rejected`, or `failed` (or `in_review` while it waits for a manual decision); poll `GET /api/relay/rest/phone_numbers/{id}/cnam` to follow it. After approval it is the number's `cnam`. Propagation takes up to 48 hours. SignalWire trims the name, collapses whitespace, and uppercases it; the result must be at most 15 characters, start with a letter or digit, and contain only letters, digits, spaces, and `& ' . , -`, or the request returns `422`. Updating the phone number's `name` only renames it in your project.

### STIR/SHAKEN attestation

Levels **A** and **B** require vetting. Request it with a SignalWire support ticket. Once vetting is complete, SignalWire assigns the level from what it has verified. **A (Full)** means both your identity and your authorization to use the calling number are verified. Calls from a number bought on or ported to SignalWire, in the same project that places the call, receive **A**. **B (Partial)** means your identity is verified but your authorization to use the number is not. Calls from a verified caller ID number or an imported phone number receive **B**. See [STIR/SHAKEN](https://signalwire.com/docs/platform/voice/stir-shaken).

A blocked outbound call can be diagnosed from the SIP response the destination network returned. An analytics program blocks the call with SIP `603` and a `Reason` header whose text starts with `v=analytics1` (`603+`). That header includes a redress contact, usually a `url`, and can include an `id`. `607 Unwanted` means the called party marked the call unwanted. `608 Rejected` means an intermediary rejected it; the intermediary's contact is in the `Call-Info` header (`purpose=jwscard`). In the US, a terminating provider that blocks on analytics returns `603+` instead. Get the code and `Reason` header from SignalWire Support with the call's Segment ID from Dashboard Logs. Support can review the account for A attestation, set CNAM where the number's carrier supports it, confirm the number is assigned to you, and investigate the failed call. SignalWire can't remove a label or block that another carrier or reputation provider applied. See [Resolve spam labels and blocked calls](https://signalwire.com/docs/platform/voice/resolving-spam-labels).

## Number Porting

### Porting Numbers to SignalWire

1. **Dashboard**: Go to **Phone Numbers** → **Port Numbers**
2. Provide:
   - Numbers to port
   - Current carrier information
   - Account details
   - Letter of Authorization (LOA)
3. Submit port request
4. SignalWire coordinates with losing carrier
5. Port completes (usually 7-14 business days)

### Port Status

Check port status in Dashboard or via API:

```python
response = requests.get(
    f"{space_url}/api/relay/rest/port_requests/{port_request_id}",
    auth=HTTPBasicAuth(project_id, api_token)
)

port = response.json()
print(f"Status: {port['status']}")
print(f"Expected completion: {port['completion_date']}")
```

## Number Capabilities

### Checking Capabilities

```python
response = requests.get(
    f"{space_url}/api/relay/rest/phone_numbers/{number_sid}",
    auth=HTTPBasicAuth(project_id, api_token)
)

number = response.json()
capabilities = number['capabilities']

print(f"Voice: {capabilities.get('voice')}")
print(f"SMS: {capabilities.get('sms')}")
print(f"MMS: {capabilities.get('mms')}")
print(f"Fax: {capabilities.get('fax')}")
```

### Capability Types

- **voice**: Can make/receive calls
- **sms**: Can send/receive SMS
- **mms**: Can send/receive MMS (media messages)
- **fax**: Can send/receive fax

## Bulk Operations

### Purchase Multiple Numbers

```python
def purchase_numbers(area_code, count):
    """Purchase multiple numbers in the same area code"""

    # Search for available numbers
    search_response = requests.get(
        f"{space_url}/api/relay/rest/phone_numbers/search",
        auth=HTTPBasicAuth(project_id, api_token),
        params={"areacode": area_code, "limit": count}
    )

    available = search_response.json()

    purchased = []
    for number_data in available[:count]:
        purchase_response = requests.post(
            f"{space_url}/api/relay/rest/phone_numbers",
            auth=HTTPBasicAuth(project_id, api_token),
            json={
                "phone_number": number_data['phone_number'],
                "friendly_name": f"Line {len(purchased) + 1}"
            }
        )

        if purchase_response.status_code == 201:
            purchased.append(purchase_response.json())

    return purchased

# Purchase 5 numbers in 555 area code
numbers = purchase_numbers("555", 5)
print(f"Purchased {len(numbers)} numbers")
```

### Configure Multiple Numbers

```python
def configure_all_numbers(config):
    """Apply same configuration to all numbers"""

    # Get all numbers
    response = requests.get(
        f"{space_url}/api/relay/rest/phone_numbers",
        auth=HTTPBasicAuth(project_id, api_token)
    )

    numbers = response.json()

    for number in numbers:
        requests.put(
            f"{space_url}/api/relay/rest/phone_numbers/{number['sid']}",
            auth=HTTPBasicAuth(project_id, api_token),
            json=config
        )

    print(f"Configured {len(numbers)} numbers")

# Configure all numbers with same settings
configure_all_numbers({
    "voice_url": "https://example.com/swml",
    "sms_url": "https://example.com/incoming-sms"
})
```

## Number Groups & Pooling

### Creating Number Pools

Group numbers for round-robin or load balancing:

```python
number_pool = {
    'sales': ['+15551111111', '+15551111112', '+15551111113'],
    'support': ['+15552222221', '+15552222222'],
    'billing': ['+15553333331']
}

def get_next_available_number(department):
    """Get next available number from pool (simple round-robin)"""
    pool = number_pool.get(department, [])
    # Implement your logic (database, Redis, etc.)
    return pool[0] if pool else None
```

## Compliance & Best Practices

### A2P 10DLC Registration (US SMS)

For business messaging on local numbers:

1. **Register your brand** in Dashboard
2. **Create campaigns** describing use cases
3. **Associate numbers** with campaigns
4. **Wait for approval** (can take 1-2 weeks)

### International Numbers

Different countries have different requirements:

- **UK**: May require business address
- **Canada**: Similar to US
- **Other regions**: Check specific requirements in Dashboard

### Number Verification

Some carriers require ownership verification:

```python
# Initiate verification
response = requests.post(
    f"{space_url}/api/relay/rest/phone_numbers/{number_sid}/verify",
    auth=HTTPBasicAuth(project_id, api_token),
    json={
        "verification_type": "sms",  # or "voice"
        "phone_number": "+15559876543"  # Number to receive code
    }
)

# Submit verification code
verify_response = requests.put(
    f"{space_url}/api/relay/rest/phone_numbers/{number_sid}/verify",
    auth=HTTPBasicAuth(project_id, api_token),
    json={
        "verification_code": "123456"
    }
)
```

## Monitoring & Analytics

### Number Usage Tracking

```python
def get_number_usage(number_sid):
    """Get usage statistics for a number"""

    # Get calls for this number
    calls_response = requests.get(
        f"{space_url}/api/calling/calls",
        auth=HTTPBasicAuth(project_id, api_token),
        params={
            "to": number_sid,  # or "from" for outbound
            "start_date": "2025-01-01",
            "end_date": "2025-01-31"
        }
    )

    # Get messages for this number
    messages_response = requests.get(
        f"{space_url}/api/messaging/messages",
        auth=HTTPBasicAuth(project_id, api_token),
        params={
            "to": number_sid,
            "start_date": "2025-01-01",
            "end_date": "2025-01-31"
        }
    )

    return {
        "calls": len(calls_response.json()),
        "messages": len(messages_response.json())
    }
```

## Troubleshooting

### Common Issues

**Number not receiving calls**:
- Check voice_url is accessible via HTTPS
- Verify voice_url returns valid SWML
- Check Dashboard logs for errors

**SMS not working**:
- Verify number has SMS capability
- Check sms_url is configured
- Ensure A2P 10DLC registration (US)
- Check for carrier blocks

**E911 not registered**:
- Verify the address was created with `emergency_enabled` and validated
- Poll the number until `e911_status` is `active` (typically a few minutes)
- Check the address fields match the create-address request

## Campaign Registry for Messaging (A2P 10DLC)

### Why Registration is Required

**CRITICAL:** All A2P (Application-to-Person) messaging to US numbers requires campaign registration to prevent spam and ensure deliverability.

### Registration Process

#### 1. Create Brand

Navigate to: **Messaging Campaigns** > **Brands** > **New**

```python
# Create brand via API
response = requests.post(
    f"{space_url}/api/messaging/brands",
    auth=HTTPBasicAuth(project_id, api_token),
    json={
        "legal_name": "Acme Corporation",
        "ein": "12-3456789",
        "business_type": "corporation",  # or "llc", "nonprofit", "sole_proprietor"
        "email": "compliance@acme.com",
        "phone": "+15551234567",
        "address": {
            "street": "123 Main St",
            "city": "Anytown",
            "state": "CA",
            "postal_code": "90210",
            "country": "US"
        },
        "vertical": "healthcare"  # or "retail", "finance", etc.
    }
)

brand_id = response.json()['id']
print(f"Brand created: {brand_id}")
```

**Required Information:**
- Legal business name
- EIN/Tax ID
- Business type and vertical
- Contact information
- Physical address

**Processing Time:** 1-5 business days for approval

#### 2. Create Campaign

Navigate to: **Messaging Campaigns** > **Campaigns** > **New**

```python
# Create campaign via API
response = requests.post(
    f"{space_url}/api/messaging/campaigns",
    auth=HTTPBasicAuth(project_id, api_token),
    json={
        "brand_id": brand_id,
        "use_case": "appointment_reminders",
        "description": "Automated appointment confirmation and reminder messages to patients",
        "sample_messages": [
            "Hi {name}, your appointment is confirmed for {date} at {time}. Reply STOP to opt out.",
            "Reminder: You have an appointment tomorrow at {time}. Reply C to confirm or R to reschedule.",
            "Your test results are ready. Please call our office at (555) 123-4567 to discuss."
        ],
        "message_volume": "500",  # Estimated messages per day
        "opt_in_workflow": "Patients opt-in during account creation and first visit",
        "opt_out_keywords": ["STOP", "UNSUBSCRIBE", "CANCEL"],
        "help_keywords": ["HELP", "INFO"],
        "help_message": "For support, call (555) 123-4567 or visit example.com"
    }
)

campaign_id = response.json()['id']
print(f"Campaign created: {campaign_id}")
```

**Campaign Use Cases:**
- `appointment_reminders`
- `account_notifications`
- `customer_care`
- `delivery_notifications`
- `fraud_alert`
- `higher_education`
- `marketing`
- `mixed`
- `polling_voting`
- `public_service_announcement`

**Processing Time:** 1-2 weeks for carrier approval

#### 3. Associate Numbers with Campaign

```python
# Associate phone number with campaign
response = requests.put(
    f"{space_url}/api/relay/rest/phone_numbers/{number_sid}",
    auth=HTTPBasicAuth(project_id, api_token),
    json={
        "messaging_campaign_id": campaign_id
    }
)

if response.status_code == 200:
    print(f"Number associated with campaign")
else:
    print(f"Error: {response.text}")
```

**Dashboard Method:**
1. Go to **Phone Numbers**
2. Select number
3. Under **Messaging Settings**
4. Select campaign from dropdown
5. Save

### Best Practices for Campaign Registration

1. **Accurate Description:** Be specific about message content
2. **Sample Messages:** Provide realistic examples with opt-out language
3. **Volume Estimates:** Be conservative but realistic
4. **Opt-In Process:** Clearly document how users consent
5. **Multiple Campaigns:** Create separate campaigns for different purposes

### Campaign Monitoring

```python
def check_campaign_status(campaign_id):
    """Monitor campaign approval status"""

    response = requests.get(
        f"{space_url}/api/messaging/campaigns/{campaign_id}",
        auth=HTTPBasicAuth(project_id, api_token)
    )

    campaign = response.json()

    return {
        'status': campaign.get('status'),  # pending, approved, rejected
        'approval_date': campaign.get('approval_date'),
        'rejection_reason': campaign.get('rejection_reason'),
        'throughput': campaign.get('throughput')  # messages per second
    }
```

### Compliance Requirements

**Required Elements in Messages:**
- Opt-out language: "Reply STOP to opt out"
- Sender identification: "From Acme Healthcare"
- Help keyword: "Reply HELP for support"

**Prohibited:**
- Sending to opted-out numbers
- Exceeding approved message volume
- Changing message content significantly from samples
- Sharing numbers across campaigns

## Number Association Process

### Verify Number Capabilities

```python
def verify_number_capabilities(number_sid):
    """Check if number supports desired features"""

    response = requests.get(
        f"{space_url}/api/relay/rest/phone_numbers/{number_sid}",
        auth=HTTPBasicAuth(project_id, api_token)
    )

    number = response.json()
    capabilities = number.get('capabilities', {})

    return {
        'voice': capabilities.get('voice', False),
        'sms': capabilities.get('sms', False),
        'mms': capabilities.get('mms', False),
        'fax': capabilities.get('fax', False),
        'number': number.get('phone_number'),
        'type': number.get('number_type')  # local, toll-free, mobile
    }

# Usage
caps = verify_number_capabilities(number_sid)

if not caps['sms']:
    print("Warning: Number doesn't support SMS")
if not caps['mms']:
    print("Warning: Number doesn't support MMS")
```

### Complete Number Setup

```python
def setup_business_number(phone_number, campaign_id=None):
    """Complete setup for a business phone number"""

    # Search and purchase number
    search_response = requests.get(
        f"{space_url}/api/relay/rest/phone_numbers/search",
        auth=HTTPBasicAuth(project_id, api_token),
        params={"contains": phone_number[-4:], "limit": 1}
    )

    if not search_response.json():
        print("Number not available")
        return None

    # Purchase
    purchase_response = requests.post(
        f"{space_url}/api/relay/rest/phone_numbers",
        auth=HTTPBasicAuth(project_id, api_token),
        json={
            "phone_number": phone_number,
            "friendly_name": "Main Business Line"
        }
    )

    number_sid = purchase_response.json()['sid']

    # Configure voice
    requests.put(
        f"{space_url}/api/relay/rest/phone_numbers/{number_sid}",
        auth=HTTPBasicAuth(project_id, api_token),
        json={
            "voice_url": "https://yourserver.com/swml/main-menu",
            "voice_method": "GET",
            "status_callback": "https://yourserver.com/call-status"
        }
    )

    # Configure messaging
    config = {
        "sms_url": "https://yourserver.com/incoming-sms",
        "sms_method": "POST"
    }

    # Associate with campaign if provided
    if campaign_id:
        config["messaging_campaign_id"] = campaign_id

    requests.put(
        f"{space_url}/api/relay/rest/phone_numbers/{number_sid}",
        auth=HTTPBasicAuth(project_id, api_token),
        json=config
    )

    # Register an E911 address and assign it to the number
    address_response = requests.post(
        f"{space_url}/api/relay/rest/addresses",
        auth=HTTPBasicAuth(project_id, api_token),
        json={
            "label": "Acme Corp",
            "first_name": "Acme",
            "last_name": "Corp",
            "street_number": "123",
            "street_name": "Main St",
            "city": "Anytown",
            "state": "CA",
            "postal_code": "90210",
            "country": "US",
            "emergency_enabled": True
        }
    )

    address_id = address_response.json()["id"]

    requests.post(
        f"{space_url}/api/relay/rest/phone_numbers/{number_sid}/e911_address",
        auth=HTTPBasicAuth(project_id, api_token),
        json={"e911_address_id": address_id}
    )

    print(f"Number {phone_number} fully configured")
    return number_sid
```

### Bulk Number Management

```python
def configure_number_pool(area_code, count, campaign_id):
    """Purchase and configure multiple numbers"""

    # Search for numbers
    search_response = requests.get(
        f"{space_url}/api/relay/rest/phone_numbers/search",
        auth=HTTPBasicAuth(project_id, api_token),
        params={"areacode": area_code, "limit": count}
    )

    numbers = search_response.json()[:count]

    configured_numbers = []

    for number_data in numbers:
        number_sid = purchase_and_configure(
            number_data['phone_number'],
            campaign_id
        )

        if number_sid:
            configured_numbers.append(number_sid)

    return configured_numbers
```

## Next Steps

- [Inbound Call Handling](inbound-call-handling.md) - Configure voice_url with SWML
- [Messaging](messaging.md) - Configure sms_url webhooks and campaigns
- [Webhooks & Events](webhooks-events.md) - Handle status callbacks
- [Outbound Calling](outbound-calling.md) - Use numbers for outbound calls
