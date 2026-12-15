# AI Agent Prompting

## Overview

Master the art of prompting AI voice agents for production use. This guide covers best practices, frameworks, and anti-patterns learned from real-world deployments.

## Related Workflows

- [Voice AI](voice-ai.md) - Overview and decision guide
- [AI Agent SDK Basics](ai-agent-sdk-basics.md) - Python SDK fundamentals
- [AI Agent Functions](ai-agent-functions.md) - SWAIG function patterns
- [AI Agent Deployment](ai-agent-deployment.md) - Production deployment

## Core Principle: Treat AI Like a Person

> "How would you instruct your mother to do the task you want done?" - Brian West

AI agents respond to natural language instructions, not programming commands:

- Use clear, natural language instructions
- Avoid programming mentality - guide, don't command
- Less is more - avoid over-prompting
- Use positive sequential instructions, not rigid "never" statements

## Prompting Best Practices

### 1. Use Clear, Concise Language

**Good:**
```
Transfer the caller after you validate their account.
```

**Bad (Too Strong):**
```
Never transfer the call until you validate their account.
```

The word "never" creates rigid behavior that prevents proper execution. Strong negative language confuses AI agents.

State what the agent should do. Anything that must never happen is enforced in code, not the prompt: see [Code Runs the Agent](ai-agent-patterns.md#code-runs-the-agent).

### 2. Avoid Overprompting

Less is more - don't give excessive information:

**Example of overprompting:**
```
You must always greet the customer. Never forget to greet them. Make absolutely sure you say hello. Don't skip the greeting under any circumstances.
```

**Better:**
```
Greet the customer warmly.
```

**Why this matters:**
- Break complex tasks across multiple AI agents
- Each agent should have a focused, specific purpose
- Too much information creates confusion

### 3. Address Edge Cases in Prompts

**Example:**
```
You always have pizza in stock. Never tell customers you're out of pizza.
```

Without this instruction, AI might occasionally hallucinate being out of stock, even when you have inventory.

**Pattern:**
```python
self.agent.set_prompt(text="""
You are a restaurant order taker.

Important facts:
- We always have burgers available
- Delivery time is always 30 minutes
- We accept cash and credit cards only

Never tell customers we're out of stock on menu items.
""")
```

### 4. Use Sequential Steps, Not Rigid Rules

**Good (Sequential):**
```
Steps:
1. Greet the caller
2. Ask how you can help
3. Gather necessary information
4. Transfer to the appropriate department
```

**Bad (Rigid):**
```
Never transfer without greeting.
Never ask for information before greeting.
You must always greet first, no exceptions.
```

**Why sequential works better:**
- AI understands workflow progression
- Allows for natural conversation flow
- Accommodates interruptions gracefully

## The RISE-M Prompt Framework

The RISE-M framework provides structured prompting:
- **R**ole: Define the agent's role
- **I**nstructions: Clear step-by-step guidance
- **S**teps: Numbered workflow
- **E**xpectations: Desired outcomes
- **M**ethods: Tools and functions available

**Example:**

```python
self.agent.set_prompt(text="""
Role: You are Tina, a professional receptionist for Spacely Sprockets.

Instructions:
- Answer the phone professionally
- Gather caller information before transferring
- Use available functions to help callers

Steps:
1. Greet the caller based on time of day
2. Ask how you can assist them
3. Get their name, company name, and phone number
4. Transfer to the appropriate department if needed
5. If you've helped the customer, thank them and hang up

Expectations:
- Be polite and professional at all times
- Never share confidential company information
- Transfer calls only after gathering required information

Methods:
- Use transfer_to_sales for sales inquiries
- Use transfer_to_support for technical issues
""")
```

### RISE-M in Practice

```python
class ReceptionistAgent(AgentBase):
    def __init__(self):
        super().__init__(name="receptionist")

        # Role
        self.prompt_add_section(
            "Role",
            "You are Sarah, a professional receptionist for TechCorp."
        )

        # Instructions
        self.prompt_add_section(
            "Instructions",
            """- Answer professionally and courteously
- Listen carefully to caller needs
- Use functions to assist callers"""
        )

        # Steps
        self.prompt_add_section(
            "Steps",
            """1. Greet caller with time-appropriate greeting
2. Ask how you can assist them
3. Collect: name, company, callback number
4. Route to appropriate department or take message"""
        )

        # Expectations
        self.prompt_add_section(
            "Expectations",
            """- Professional tone at all times
- Complete information gathering before transfer
- Confirm all details with caller"""
        )

        # Methods (functions define themselves via decorator)
```

## Voice Configuration

### Basic Voice Settings

```python
# Add language with specific voice
agent.add_language("English", "en-US", "rime.spore")

# A second language is another fixed voice, not an answer in the caller's language.
# Answering in the caller's language needs set_multilingual() in Python or setMultilingual() in TypeScript (ai.multilingual). code "multi" turns on code-switching mode and still uses this entry's one voice.
agent.add_language("English", "en-US", "rime.spore")
agent.add_language("Spanish", "es-MX", "rime.spore")

# Other engines
agent.add_language("English", "en-US", "elevenlabs.josh")
agent.add_language("English", "en-US", "openai.nova")
```

**Always name the engine.** A bare voice name resolves against `elevenlabs`, and an agent with no `voice` at all gets `elevenlabs.mark` — both defaults changed in 2026. See [Voice AI](voice-ai.md#voice-selection).

**Available TTS Engines:**
- **ElevenLabs** (default engine; `mark` is the default voice, included in the regular agent price): `elevenlabs.mark`, `elevenlabs.josh`
- **Rime**: `rime.spore`, `rime.marsh`
- **OpenAI**: `openai.nova`, `openai.alloy`
- **Google**: `gcloud.en-US-Neural2-A`
- **Azure**: `azure.en-US-JennyNeural`
- **Amazon Polly**: `amazon.Matthew`, `amazon.Joanna`
- **Deepgram**: `deepgram.aura-asteria-en`

For complete voice configuration (fillers, pronunciation, hints), see: [reference/sdk/voice-configuration.md](../reference/sdk/voice-configuration.md)

### Multi-Language Support

`add_language` builds `languages`: each entry is one voice. `code` `"multi"` turns on code-switching mode, and the agent still answers in that entry's voice. Outside that mode, `multi` is an ordinary language code. To answer in the caller's language, call `set_multilingual()` in Python or `setMultilingual()` in TypeScript (`ai.multilingual`, mutually exclusive with `languages`).

**Example:**

```python
class MultilingualAgent(AgentBase):
    def __init__(self):
        super().__init__(name="multilingual")

        # Fixed voices. This does not switch the reply language to the caller.
        self.add_language("English", "en-US", "rime.spore")
        self.add_language("Spanish", "es-MX", "rime.spore")
        self.add_language("French", "fr-FR", "rime.spore")

        # Single prompt works for all languages
        self.prompt_add_section(
            "Role",
            "You are a customer service agent."
        )
```

**Static Greeting for Compliance:**

```yaml
# SWML version for required disclosures
- play:
    urls:
      - "say:English greeting and disclosure"
      - "say:Spanish greeting and disclosure"
- ai:
    prompt: "Your instructions here"
```

This ensures compliance requirements are met (e.g., call recording disclosure) while still leveraging multi-language AI.

### Voice Cloning and Premium Voices

**Voice Cloning Benefits:**
- Clone your voice with 11 Labs
- Speak 29 languages in your own voice
- Maintains consistency across languages
- Preserves brand voice

**Available TTS Providers:**
- Google (default, included)
- 11 Labs (premium, clone your own voice)
- OpenAI TTS
- PlayHT (for emotions)

## Latency Optimization

### Filler Strategies

**1. Speech Fillers:**

```yaml
# SWML version
fillers:
  - "Let me look that up for you"
  - "One moment please"
  - "Just checking on that"
```

```python
# SDK version
agent.set_params({
    "fillers": [
        "Let me look that up for you",
        "One moment please",
        "Just checking on that"
    ]
})
```

**2. Sound File Fillers:**

```yaml
functions:
  - name: lookup_order
    wait_file: "https://cdn.example.com/typing-sounds.mp3"
```

Creates natural conversation flow by playing ambient sounds (typing, paper rustling) during processing.

**3. Per-Function Fillers:**

```yaml
functions:
  - name: generate_image
    purpose: "Create custom bouquet image"
    fillers:
      en-US:
        - "Let me arrange those flowers for you"
        - "Creating your custom bouquet"
    wait_file: "https://cdn.example.com/packaging-sounds.mp3"
```

### Silence Management

```yaml
- play:
    url: "silence:1.0"  # 1 second of silence
```

Strategic silence can make conversations feel more natural.

## Handling Interruptions

### Transparent Barge

`params.transparent_barge` defaults to on. It lets the caller correct or extend what they just said. When the next statement begins within `transparent_barge_max_time` (default `3000` ms) of the previous one, the agent's turn in between is discarded and the two statements go to the model as one, each part as said. The window runs from when the previous final transcript arrived to when the next statement began: its first partial with words, its final transcript if no partial came first, or the first keypad key. Inside the window the turn is discarded whether the reply was whole, partial, or not started, and whether or not any of it played. A request still in flight is cancelled. At or past the window, the agent's turn stands, the new words are their own turn, and a request in flight plays. `0` means no limit. Speech the barge settings hold back never discards a turn on its own. With `barge_functions` off, a turn whose function ran is kept. The greeting is never discarded. Setting `barge_match_string` turns transparent barge off even when the param is `true`.

See [Interruptions (barge-in)](ai-agent-turn-taking.md#interruptions-barge-in).

## Configuration Patterns

### Conversation Flow Setup (UI Method)

Use the SignalWire Dashboard for simple agents:

```
Name: Tina
Description: You work for Spacely Sprockets. You answer the phone
and take notes on what the caller needs and can optionally transfer
elsewhere in the company.

Language: US English
Gender: Female
Voice: Neural
Personality: Professional
Time Zone: US/Central

Hours of Operation:
- Monday-Friday: 9 AM - 5 PM

Skills and Behaviors:
- Transfer Calls
  - Sales: +15551234567
  - Support: +15551234568

Conversation Flow:
Step 1: Greet the caller based on time of day and ask how you can assist them.
Step 2: Get their name, company name, and phone number before you transfer.
Step 3: If you've helped customer and there is nothing else to do, thank the caller and hang up.
```

### Advanced Configuration (SWML Method)

Use SWML for:
- Custom function integration
- Multi-language support
- Complex conditional logic
- Post-prompt processing

## Anti-Patterns to Avoid

### 1. Over-Prompting

❌ **Wrong:**
```
Never, ever transfer calls without permission.
Always ask before doing anything.
Don't forget to verify the customer.
Make absolutely sure you collect all information.
```

✅ **Right:**
```
Transfer calls after verification.
Collect name, phone, and issue before transferring.
```

**Why:** LLMs respond better to clear, concise instructions. Strong negative language creates confusion.

### 2. Prompts Are Not Code

A prompt that tries to be a program asks the model to follow control flow, and the model follows it most of the time.

❌ **Wrong:** the flow and the rule live in the prompt.

```text
Step 1: Ask for the account number.
Step 2: Ask for the PIN.
If the caller says they forgot their PIN, go to step 5.
You MUST verify the PIN before any transfer.
Step 3: Ask what they need, then transfer them.
```

✅ **Right:** steps hold the flow, and a handler holds the rule. Each step offers only its own functions, and the `verify` step is not offered a way to move on:

```yaml
- ai:
    prompt:
      text: You are the front desk for Acme Bank.
      contexts:
        default:
          steps:
            - name: verify
              text: Ask for the caller's account number and PIN, then check them with verify_pin.
              functions: [verify_pin]
              valid_steps: []
            - name: route
              text: Ask what the caller needs, then send them to the right team with transfer_call.
              functions: [transfer_call]
              valid_steps: []
    SWAIG:
      functions:
        - function: verify_pin
          description: Check the caller's account number and PIN.
          web_hook_url: https://example.com/swaig
          parameters:
            type: object
            properties:
              account: { type: string }
              pin: { type: string }
            required: [account, pin]
        - function: transfer_call
          description: Transfer the caller to a team.
          web_hook_url: https://example.com/swaig
          parameters:
            type: object
            properties:
              team: { type: string, enum: [billing, support] }
            required: [team]
```

The `verify_pin` handler checks the PIN against your records. On a match it marks the call verified in your store, keyed by `call_id`, and returns `{"response": "Verified.", "action": [{"change_step": "route"}]}`. On a miss it returns a `response` telling the agent to ask again, and the call stays in `verify`. The `transfer_call` handler looks up `call_id` in the same store and refuses to transfer until it is verified, whatever the model sends. When it is verified, it maps `team` to a destination and returns `{"action": [{"transfer": "<section or URL>"}]}`.

The prompt still says what each step is for. It doesn't have to enforce anything. See [Code Runs the Agent](ai-agent-patterns.md#code-runs-the-agent).

### 3. Relying on AI to Remember Facts

❌ **Wrong:**
```python
self.agent.set_prompt(text="""
Our hours are 9 AM to 5 PM Monday through Friday.
We're located at 123 Main St.
Our products include widgets, gadgets, and gizmos priced at $10, $20, and $30.
""")
```

✅ **Right:**
```python
@AgentBase.tool(name="get_hours", description="Get business hours", parameters={})
def get_hours(self, args, raw_data):
    """Get business hours"""
    return FunctionResult("We're open 9 AM to 5 PM Monday through Friday")

@AgentBase.tool(name="get_location", description="Get business location", parameters={})
def get_location(self, args, raw_data):
    """Get business location"""
    return FunctionResult("We're located at 123 Main St")

@AgentBase.tool(name="get_products", description="Get product catalog", parameters={})
def get_products(self, args, raw_data):
    """Get product catalog"""
    products = database.query("SELECT * FROM products")
    return FunctionResult(format_product_list(products))
```

**Why:** Use functions for all data retrieval. AI can hallucinate or misremember embedded facts.

### 4. Exposing Sensitive Data to LLM

❌ **Wrong:**
```yaml
- ai:
    prompt: "Collect credit card number and repeat it back"
```

✅ **Right:**
```yaml
- pay:
    payment_method: credit_card
    payment_handler: "https://yourserver.com/payment-processor"
# Payment info bypasses LLM completely
```

## Testing Prompts

### Test Continuously

AI behavior is probabilistic:
- Test after every prompt change
- Use real phone calls, not just webhooks
- Test with different voices and accents
- Monitor post-prompt data religiously
- Iterate constantly based on real usage

### Testing Checklist

**After every prompt change:**
- Test with different phrasings
- Test edge cases
- Test failure scenarios
- Test with real phone calls (not just webhooks)

**Variables to test:**
- Different accents
- Different speech patterns
- Background noise
- Poor audio quality
- Mumbling/unclear speech

### A/B Testing Prompts

```python
import random

class ABTestAgent(AgentBase):
    def __init__(self):
        super().__init__(name="ab-test")

        # Randomly select prompt variant
        if random.random() < 0.5:
            # Variant A
            self.prompt_add_section("Role", "You are a friendly agent.")
        else:
            # Variant B
            self.prompt_add_section("Role", "You are a professional agent.")
```

- Test two prompt variations
- Compare success rates
- Iterate on winner
- Document results

## Production Best Practices

### Clear Prompts

```python
# Good prompt
self.agent.set_prompt(text="""
You are a technical support agent.

Role: Help customers troubleshoot their devices
Tone: Patient and helpful
Process:
1. Ask what device they're using
2. Ask what problem they're experiencing
3. Provide step-by-step solutions
4. If unresolved, offer to create a support ticket

Do NOT: Make promises about timelines or refunds
""")

# Avoid vague prompts
# Bad: "You help customers"
```

### Function Documentation

```python
@AgentBase.tool(
    name="check_inventory",
    description="Call when the caller asks whether a product is in stock or how many are on hand. For the price, call check_price (a separate tool).",
    parameters={
        "product_id": {
            "type": "string",
            "description": "Unique product identifier (e.g., 'PROD-12345')"
        },
        "location": {
            "type": "string",
            "description": "Storage location to check (default: 'warehouse')",
            "enum": ["warehouse", "store", "returns"],
            "required": False
        }
    }
)
def check_inventory(self, args, raw_data):
    """
    Check product inventory levels

    Args:
        product_id: Unique product identifier (e.g., "PROD-12345")
        location: Storage location to check (default: "warehouse")

    Returns:
        Current inventory count and location
    """
    # Implementation...
```

### Conversational Responses

```python
# Good: Natural, helpful
"I found your order! It was shipped on January 10th and should arrive by January 15th."

# Avoid: Robotic, technical
"Order status: SHIPPED. Ship date: 2025-01-10. ETA: 2025-01-15."
```

### Monitor Post-Prompt Data

```yaml
ai:
  params:
    post_prompt_url: "https://yourserver.com/analytics"
    post_prompt: |
      Summarize this conversation as JSON:
      {
        "intent": "primary reason for call",
        "resolved": true/false,
        "sentiment": "positive/neutral/negative",
        "topics": ["list", "of", "topics"],
        "action_items": []
      }
```

Use this data to:
- Track success rates
- Identify problem areas
- Tune prompts
- Measure customer satisfaction

## Common Issues and Solutions

### Issue: AI Not Calling Functions

**Symptoms:**
- Function never triggers
- AI tries to answer without data

**Solutions:**
1. Make function purpose clearer
2. Explicitly mention function in prompt
3. Reduce prompt complexity
4. Test function independently with webhook.site

**Example fix:**

```python
# Before (vague)
@AgentBase.tool(name="lookup", description="Lookup data", parameters={...})

# After (clear)
@AgentBase.tool(
    name="check_order_status",
    description="Check the status of a customer's order using their order number",
    parameters={...}
)
```

### Issue: AI Hallucinating Information

**Symptoms:**
- AI provides incorrect data
- Makes up information

**Solutions:**
1. Use SWAIG functions for all data lookup
2. Add explicit negating statements:
   ```
   If you don't know something, say "I don't have that information"
   You only know information provided through functions
   ```
3. Use DataSphere for knowledge base
4. Reduce temperature/top_p settings

**Example:**

```python
self.prompt_add_section(
    "Knowledge Boundaries",
    """You only know information provided through your functions.
    If you don't have access to information, say "I don't have that information."
    Never make up or guess information."""
)
```

### Issue: Loop Detection Triggering Too Soon

**Symptoms:**
- Call ends after valid attempts
- Users disconnected prematurely

**Solutions:**
```yaml
# Increase loop threshold in your SWML
- cond:
    - when: "vars.loop > 5"  # Was 2
```

## Inner Dialog

A second model watching the conversation and writing down what the agent should know. It runs on its own thread, on its own model, and never speaks to the caller.

The parameters are documented at `/docs/swml/reference/calling/ai/params`. **The behavior below is not on the docs site** — it was verified against the running platform.

### What it produces

A journal: a bounded set of notes plus a set of numeric dials. The helper *proposes* mutations; platform code decides what actually lands — assigning ids, stamping turns, clamping values, enforcing caps, and rejecting anything malformed.

The journal is rendered into every agent request as the agent's own knowledge, roughly:

```
What I know about this caller:
- They have a negative balance of $42.10 on account 8871.
- They are calling about the same charge as last week.

How this caller seems to me:
- frustration: 0.60
- intent: dispute a charge
```

There is no helper persona, and no instruction telling the agent how to treat the block. That is deliberate: **anything addressed to the model can be replied to out loud.** A block that said "your assistant has observed..." would eventually get read to the caller. Written as something the agent simply knows, it cannot be.

### When it runs

Once per settled turn — after the user's input is in the conversation and the barge-in keep/remove/combine decision has been made. Barged turns signal as reliably as clean ones, so an agent that gets interrupted a lot is not getting worse notes.

A final dials-only pass runs after the agent's last request, so closing turns are accounted for.

### Parameters

In `ai.params`:

| Key | Type / Default | Meaning |
|-----|----------------|---------|
| `enable_inner_dialog` | boolean, `false` | Master switch |
| `inner_dialog_prompt` | string | The assistant's personality, given to the helper as context. Documented default: *"The assistant is intelligent and straightforward, does its job well and is not excessively polite."* |
| `inner_dialog_model` | string | Which model the helper uses. Defaults to `ai_model`. |
| `inner_dialog_scorecard` | `true` or object | Defines the dials. See [Gotchas](#gotchas) |
| `inner_dialog_synced` | boolean | Has no effect. `prompt.confidence` and `post_prompt.confidence` also have no effect |

Default dial set: `sentiment`, `engagement`, `frustration`, `rapport`, `read_confidence`, `expertise`, `intent`, `profile`. Passing an object overrides them by key.

### The practical hook: `global_data.scorecard`

**The dials are published into `global_data.scorecard`.** That is where agent logic and SWAIG functions read them — it is what makes inner dialog actionable rather than merely observed.

```yaml
- ai:
    prompt:
      text: "You are a support agent."
    params:
      inner_dialog_scorecard: true      # turns inner dialog on
    SWAIG:
      functions:
        - function: escalate_to_human
          purpose: "Escalate when the caller is losing patience"
          web_hook_url: "https://yourserver.com/escalate"
```

Your `escalate_to_human` endpoint receives `global_data.scorecard` alongside the usual payload, so it can branch on `frustration` without the model having to describe the caller's mood in words.

## Gotchas

These behaviors are not on the docs site.

- **`inner_dialog_scorecard` turns inner dialog on by itself.** You don't also need `enable_inner_dialog`.
- **Inner dialog bills per minute while it's enabled.**

## Next Steps

- [AI Agent Functions](ai-agent-functions.md) - Learn SWAIG function patterns
- [AI Agent SDK Basics](ai-agent-sdk-basics.md) - Python SDK fundamentals
- [AI Agent Deployment](ai-agent-deployment.md) - Deploy to production
- [Voice AI](voice-ai.md) - Complete overview and examples
