# Voice and TTS Configuration Reference

Complete reference for voice configuration, TTS engines, languages, fillers, and pronunciation rules.

## Import

```python
from signalwire import AgentBase
```

## Language Configuration

### add_language()

Add a language with voice configuration to the agent.

```python
def add_language(
    self,
    name: str,
    code: str,
    voice: str | list[str],
    speech_fillers: Optional[List[str]] = None,
    function_fillers: Optional[List[str]] = None,
    engine: Optional[str] = None,
    model: Optional[str] = None
) -> 'AgentBase'
```

**Parameters:**
- `name` - Human-readable language name (e.g., "English", "Spanish")
- `code` - Language code (e.g., "en-US", "es-MX", "fr-FR")
- `voice` - One TTS voice, or a list of up to 8 (see formats below)
- `speech_fillers` - Phrases for natural speech pauses
- `function_fillers` - Phrases while executing functions
- `engine` - Explicit TTS engine name. Not allowed with a list of voices
- `model` - Explicit TTS model name. Not allowed with a list of voices

**Returns:** Self for method chaining

### Voice Format Options

#### Simple Voice Name
```python
# Resolves against elevenlabs (since 2026-08-13) - NOT the engine you may expect.
# Prefer the combined format below.
agent.add_language("English", "en-US", "mark")
```

#### Combined Format: engine.voice:model
```python
agent.add_language("English", "en-US", "elevenlabs.josh:eleven_turbo_v2_5")
agent.add_language("English", "en-US", "rime.spore:coda")
```

#### Explicit Parameters
```python
agent.add_language(
    "English",
    "en-US",
    "josh",
    engine="elevenlabs",
    model="eleven_turbo_v2_5"
)
```

#### A list of voices

A list holds up to 8 voices, each in the `engine.voice:model` form. The first voice speaks, and the platform tries the rest in order when it fails. A list is sent as written, even with one item, and cannot be combined with `engine` or `model`. An empty voice, an empty list, more than 8 voices, a non-string entry, or a list combined with `engine` or `model` raises `ValueError`.

```python
agent.add_language(
    "English", "en-US",
    ["elevenlabs.rachel:eleven_flash_v2_5", "cartesia.kurt"],
)
```

After that list, the platform tries `set_fallback_voice()`, then its own last resort.

### set_agent_voice() / set_fallback_voice() / set_default_voice()

Each takes one `engine.voice:model` voice, or a list of up to 8. `None` clears the setting. A one-item list stays a list.

The platform tries voices in this order: the language's own voice or list, the agent's voice for a language that has none, the fallback list, and the platform's own last resort.

- `set_agent_voice(voice)` sets the `ai` verb's own `voice`. A language added with no voice of its own uses it.
- `set_fallback_voice(voice)` sets `fallback_voice`. Those voices are tried once the language's voices, or the agent's, have all failed.
- `set_default_voice(voice)` fills every voice field the agent leaves empty, including a multilingual language with no voice. A voice the agent sets with `set_agent_voice()`, `add_language()`, or `set_multilingual()` takes precedence. A mapping from language codes to a voice or a list uses a `"default"` entry for the rest. The platform matches a language by its exact code, then by its base language (`es` for `es-MX`), then by `"default"`. When the agent has no multilingual languages of its own, the mapping's languages become them. The SDK sets the SWML variable `default_voice` with a `set` verb just before the `ai` verb.

```python
agent.add_language("English", "en-US", ["elevenlabs.rachel:eleven_flash_v2_5", "cartesia.kurt"])
agent.set_fallback_voice(["rime.spore:arcana", "elevenlabs.josh"])
agent.set_default_voice({"es": "elevenlabs.lucia", "default": "rime.spore"})
```

Mid-call, `FunctionResult.change_voice()` replaces the current language's voice from the next batch of speech on, never in the middle of an utterance, and stays with that language for the rest of the call. A list gives fallbacks. When every voice in the list fails, the platform moves on to the agent's fallback voices.

### set_languages()

Set all language configurations at once.

```python
def set_languages(self, languages: List[Dict[str, Any]]) -> 'AgentBase'
```

**Example:**
```python
agent.set_languages([
    {
        "name": "English",
        "code": "en-US",
        "voice": "spore",
        "engine": "rime",
        "speech_fillers": ["um", "let me think"],
        "function_fillers": ["one moment", "checking"]
    },
    {
        "name": "Spanish",
        "code": "es-MX",
        "voice": "es-MX-Neural2-A",
        "speech_fillers": ["ehm", "déjame pensar"],
        "function_fillers": ["un momento", "verificando"]
    }
])
```

## TTS Engines and Voices

### The Default Voice

An AI agent that sets no `voice` speaks with **ElevenLabs "Mark"** — compiled defaults are engine `elevenlabs`, voice `mark`. Mark is included in the regular AI agent price; it is not a premium add-on.

Two separate changes produced this, and they are easy to conflate:

| Date | Change |
|------|--------|
| 2026-08-13 | A voice string with **no engine prefix** resolves against `elevenlabs` instead of `gcloud`. |
| 2026-09-05 | An agent specifying **no `voice` at all** now gets ElevenLabs "Mark". |

Sources: `/docs/platform/changelog/2026/8/13`, `/docs/platform/changelog/2026/9/5`.

**Always declare the engine explicitly.** The default has moved twice in two months, and an agent that relies on it will change voice without a deploy.

**This default is for AI agents.** The `play` and `prompt` verbs resolve voices through a separate mapping table and land elsewhere — do not carry this answer over to them.

### Available Engines

Voice specs take the form **`engine.voice:model`** — engine and voice required, model optional and not supported by every engine. The format is case-insensitive.

Each engine has its own page carrying its voice list, supported languages, and per-engine parameters. **Fetch that page rather than trusting any voice list written down here** — catalogs change often.

| Identifier | Engine | Page under `/docs/platform/voice/tts/` |
|------------|--------|----------------------------------------|
| `amazon` | Amazon Polly | `amazon-polly` |
| `azure` | Azure | `azure` |
| `cartesia` | Cartesia | `cartesia` |
| `deepgram` | Deepgram | `deepgram` |
| `elevenlabs` | ElevenLabs — **default for AI agents** | `elevenlabs` |
| `fish` | Fish Audio | `fish` |
| `gcloud` | Google Cloud | `gcloud` |
| `grok` | Grok (xAI) | `grok` |
| `groq-tts` | Groq | `groq-tts` |
| `inworld` | Inworld | `inworld` |
| `minimax` | MiniMax | `minimax` |
| `mistral` | Mistral | `mistral` |
| `openai` | OpenAI | `openai` |
| `rime` | Rime | `rime` |
| `smallest` | Smallest.ai | `smallest` |
| `speechify` | Speechify | `speechify` |

**The Amazon identifier is `amazon`, not `polly`.**

### Renames and Deprecations

Older code will hit these (source: `/docs/platform/changelog/2026/8/5`):

- **`playai-turbo` is now `groq-tts`.** Groq retired PlayAI in December 2025 and repointed the engine at Canopy Labs' Orpheus, defaulting to `canopylabs/orpheus-v1-english`. Arabic is available via the `canopylabs/orpheus-arabic-saudi` model, shorthand `arabic`.
- **Rime's `arcana` model is deprecated.** Applications invoking it fall back to `coda`, which shares voice names. `coda` now accepts the same sampling parameters as other Rime models: `repetition_penalty`, `temperature`, `top_p`, `max_tokens`.

### Inline Expression Tags Differ by Engine

**These are not interchangeable.** Using the wrong syntax puts literal bracket text into the audio.

| Engine | Syntax | Notes |
|--------|--------|-------|
| ElevenLabs (`eleven_v3`) | `[square]` | Open vocabulary — emotions, reactions, delivery, even accents |
| Fish | `[square]` and `(paren)` | Square for free-form direction, parens for paralanguage: `(break)`, `(laugh)`, `(sigh)` |
| Inworld | `[square]` | One turn-initial emotion tag plus inline sounds. English only, marked experimental |
| Groq | `<angle>` | `<laugh>`, `<sigh>`, `<cough>` … |
| Cartesia | `[laughter]`, `[laughs]` | Broader emotion is a parameter, not a tag |
| Rime | **none**, except `spell()` | No SSML, no `<break>`, no emotion tags |
| Azure | SSML | |
| MiniMax | — | Has an `emotion` parameter instead |
| All others | — | No inline markup |

Per-language ElevenLabs parameters can be set in the `languages` block — worked example at `/docs/swml/reference/calling/ai/languages`.

### Voice Format Examples

| Engine | Example spec |
|--------|--------------|
| `elevenlabs` | `elevenlabs.mark`, `elevenlabs.josh:eleven_turbo_v2_5` |
| `rime` | `rime.spore`, `rime.spore:coda` |
| `gcloud` | `gcloud.en-US-Neural2-A` |
| `azure` | `azure.en-US-JennyNeural` |
| `amazon` | `amazon.Matthew`, `amazon.Joanna` |
| `cartesia` | `cartesia.default` |
| `deepgram` | `deepgram.aura-asteria-en` |
| `openai` | `openai.nova`, `openai.alloy` |

### Where a Voice String Works

One voice string, such as `grok.eve`, works in four places: an AI agent's `languages`, the `say_voice` of SWML `play`, and a `tts` media item (`{"type":"tts","params":{"text":...,"voice":...}}`) sent with Relay `play` or the REST Calling API `calling.play` command.

Outside an AI agent's `languages`, SWML `play`, Relay, and REST reject a voice string that contains spaces, parentheses, `/`, or other punctuation such as `,` `;` `=` `@` `#` `+` (`.`, `-`, `_`, and `:` are fine). Relay rejects that play as a bad request. REST `calling.play` returns once SignalWire accepts the command and can return success even when the voice string is rejected; the call then hears nothing. A voice string SignalWire can't use is played in a fallback voice.

- **Groq.** A model name with `/` (for example `canopylabs/orpheus-v1-english`) works only in an AI agent. Elsewhere use a shorthand (`groq-tts.troy:english`, `groq-tts.daniel:arabic`) or leave the model off for English. The shorthand `english` selects `canopylabs/orpheus-v1-english`.
- **MiniMax.** Voice IDs with spaces or parentheses (for example `Cantonese_ProfessionalHost (F)`) work only in an AI agent, where the whole voice string must be quoted: `"minimax.Cantonese_ProfessionalHost (F):speech-2.6-turbo"`.
- **Mistral** has no default voice. Always set a valid Mistral voice ID. If SignalWire can't use it, the call switches to a fallback voice or skips that speech.
- **ElevenLabs.** Use the voice ID (for example `elevenlabs.EXAVITQu4vr4xnSDxMaL`, the Sarah voice) to get the same voice everywhere. In an AI agent, many voice names select a different voice than the ID listed beside them. IDs are on `/docs/platform/voice/tts/elevenlabs`.

Source: `/docs/platform/voice/tts/` (`grok`, `groq-tts`, `minimax`, `mistral`, `elevenlabs`).

### Rime Voices

```python
agent.add_language("English", "en-US", "rime.spore")
agent.add_language("English", "en-US", "rime.marsh")

# With model specification
agent.add_language("English", "en-US", "rime.spore:coda")
```

### ElevenLabs Voices (Default Engine)

```python
# Mark is the default voice - naming it explicitly pins it against future changes
agent.add_language("English", "en-US", "elevenlabs.mark")

# ElevenLabs with model
agent.add_language("English", "en-US", "elevenlabs.josh:eleven_turbo_v2_5")
agent.add_language("English", "en-US", "elevenlabs.rachel:eleven_multilingual_v2")

# Or explicit parameters
agent.add_language(
    "English", "en-US", "josh",
    engine="elevenlabs",
    model="eleven_turbo_v2_5"
)
```

### Google Cloud Voices

```python
agent.add_language("English", "en-US", "gcloud.en-US-Neural2-F")
agent.add_language("English", "en-US", "gcloud.en-US-Wavenet-A")
```

### Azure Voices

```python
agent.add_language("English", "en-US", "azure.en-US-JennyNeural")
agent.add_language("English", "en-US", "azure.en-US-GuyNeural")
```

### Amazon Polly Voices

```python
agent.add_language("English", "en-US", "amazon.Matthew")
agent.add_language("English", "en-US", "amazon.Joanna")
```

### OpenAI Voices

```python
agent.add_language("English", "en-US", "openai.nova")
agent.add_language("English", "en-US", "openai.alloy")
agent.add_language("English", "en-US", "openai.echo")
```

## Fillers Configuration

Fillers are phrases the AI says during pauses or while processing.

### Speech Fillers vs Function Fillers

- **Speech fillers**: Used during natural speech pauses ("um", "let me think")
- **Function fillers**: Used while executing SWAIG functions ("one moment", "checking")

```python
agent.add_language(
    "English",
    "en-US",
    "rime.spore",
    speech_fillers=["um", "well", "let me think about that"],
    function_fillers=["one moment please", "let me check that", "just a second"]
)
```

### Internal Fillers (Per-Function)

Set fillers for specific internal/native functions:

```python
# Set all internal fillers at once
agent.set_internal_fillers({
    "next_step": {
        "en-US": ["Moving to the next step...", "Great, let's continue..."],
        "es": ["Pasando al siguiente paso...", "Excelente, continuemos..."]
    },
    "check_time": {
        "en-US": ["Let me check the time...", "Getting the current time..."]
    }
})

# Or add individual fillers
agent.add_internal_filler("next_step", "en-US", ["Moving on...", "Let's continue..."])
agent.add_internal_filler("check_time", "fr", ["Laissez-moi vérifier l'heure..."])
```

### Tool-Specific Fillers

When defining tools, you can specify fillers:

```python
@AgentBase.tool(
    name="lookup_order",
    description="Look up an order status",
    parameters={"order_id": {"type": "string", "description": "Order ID"}},
    fillers={"en-US": ["Let me look that up", "Checking on that order"]}
)
def lookup_order(self, args, raw_data):
    # ...
```

Or with `define_tool()`:

```python
self.define_tool(
    name="search_database",
    description="Search the database",
    parameters={"query": {"type": "string"}},
    handler=self.handle_search,
    fillers={"en-US": ["Searching...", "Let me find that"]},
    wait_file="https://example.com/searching.mp3",
    wait_file_loops=3
)
```

## Pronunciation Rules

### add_pronunciation()

Add rules to help the AI pronounce words correctly.

```python
def add_pronunciation(
    self,
    replace: str,
    with_text: str,
    ignore_case: bool = False
) -> 'AgentBase'
```

**Parameters:**
- `replace` - The expression to replace
- `with_text` - The phonetic spelling to use
- `ignore_case` - Whether to ignore case when matching

**Example:**
```python
agent.add_pronunciation("API", "A P I")
agent.add_pronunciation("SQL", "sequel")
agent.add_pronunciation("GIF", "jiff")
agent.add_pronunciation("SWML", "swim-el")
agent.add_pronunciation("SignalWire", "Signal Wire", ignore_case=True)
```

### set_pronunciations()

Set all pronunciation rules at once:

```python
agent.set_pronunciations([
    {"replace": "API", "with": "A P I"},
    {"replace": "SQL", "with": "sequel"},
    {"replace": "CLI", "with": "C L I", "ignore_case": True}
])
```

## Speech Recognition Hints

When speech recognition runs in code-switching mode (`set_multilingual()` / `setMultilingual()`, or a `languages` entry whose `code` is `multi` on a recognizer that code-switches on `multi`), string hints and `hint` values are not passed to speech recognition, and no error is returned. That covers `add_hint()`/`addHint()`, `add_hints()`/`addHints()`, and string or `hint` values from `FunctionResult.add_dynamic_hints()`/`addDynamicHints()`. For a `languages` entry, hints are dropped only while that entry is active, and only when `multi` is the first code. `code: ["en-US", "multi"]` keeps hints. Outside code-switching mode, every engine receives hints. `add_pattern_hint()`/`addPatternHint()` still emits a `hint` field; that field is dropped in this mode, and only its `pattern` and `replace` apply.

### set_multilingual()

```python
def set_multilingual(self, config: dict[str, Any]) -> 'AgentBase'
```

TypeScript: `setMultilingual(config: Record<string, unknown>): this`

### add_hints()

Add hints to improve speech recognition accuracy.

```python
agent.add_hints(["SignalWire", "SWML", "SWAIG", "WebRTC"])
agent.add_hints(["account number", "routing number", "checking", "savings"])
```

### add_pattern_hint()

Add complex hints with pattern matching:

```python
def add_pattern_hint(
    self,
    hint: str,
    pattern: str,
    replace: str,
    ignore_case: bool = False
) -> 'AgentBase'
```

**Example:**
```python
agent.add_pattern_hint(
    hint="order number",
    pattern=r"order\s*#?\s*(\d+)",
    replace="order number $1",
    ignore_case=True
)
```

## LLM Parameters

### set_prompt_llm_params()

Set LLM parameters for the main conversation.

```python
agent.set_prompt_llm_params(
    model="gpt-4o-mini",      # AI model to use
    temperature=0.7,          # Randomness (0-2)
    top_p=0.9,                # Nucleus sampling
    barge_confidence=0.6,     # Interruption confidence threshold
    presence_penalty=0.0,     # Topic diversity
    frequency_penalty=0.0     # Repetition reduction
)
```

**Available Models:**
- `gpt-4o-mini` (default)
- `gpt-4.1-mini`
- `gpt-4.1-nano`
- `nova-micro` (Amazon)
- `nova-lite` (Amazon)
- `qwen3-235b-A22b-instruct`

### set_post_prompt_llm_params()

Set LLM parameters for the post-prompt (summary generation).

```python
agent.set_post_prompt_llm_params(
    model="gpt-4o-mini",
    temperature=0.5,  # Lower for more deterministic summaries
    top_p=0.9
)
```

## Complete Example

```python
#!/usr/bin/env python3
from signalwire import AgentBase
from signalwire import FunctionResult


class MultilingualAgent(AgentBase):
    """Agent with advanced voice configuration."""

    def __init__(self):
        super().__init__(name="multilingual", port=3000)

        # Primary language with ElevenLabs
        self.add_language(
            "English",
            "en-US",
            "elevenlabs.josh:eleven_turbo_v2_5",
            speech_fillers=["um", "well", "let me think"],
            function_fillers=["one moment", "let me check"]
        )

        # Secondary language with Google
        self.add_language(
            "Spanish",
            "es-MX",
            "gcloud.es-MX-Neural2-A",
            speech_fillers=["ehm", "bueno", "déjame pensar"],
            function_fillers=["un momento", "verificando"]
        )

        # Pronunciation rules
        self.add_pronunciation("API", "A P I")
        self.add_pronunciation("SignalWire", "Signal Wire")
        self.add_pronunciation("SWML", "swim-el")

        # Speech recognition hints
        self.add_hints(["SignalWire", "account number", "order status"])

        # Internal fillers for native functions
        self.add_internal_filler("check_time", "en-US", ["Let me check the time..."])
        self.add_internal_filler("check_time", "es-MX", ["Déjame ver la hora..."])

        # LLM parameters
        self.set_prompt_llm_params(
            model="gpt-4o-mini",
            temperature=0.7,
            barge_confidence=0.6
        )

        # Build prompt
        self.prompt_add_section("Role", "You are a helpful multilingual assistant.")

    @AgentBase.tool(
        name="lookup_info",
        description="Look up information",
        parameters={"query": {"type": "string", "description": "What to look up"}},
        fillers={"en-US": ["Let me look that up for you", "Searching now"]}
    )
    def lookup_info(self, args, raw_data):
        return FunctionResult(f"Found information for: {args.get('query')}")


if __name__ == "__main__":
    agent = MultilingualAgent()
    agent.run()
```

## See Also

- [Agent Base Reference](agent-base.md) - Complete AgentBase documentation
- [AI Parameters](agent-base.md#ai-configuration-methods-from-aiconfigmixin) - Speech timeout settings
- [SWAIG Functions Reference](swaig-functions.md) - Function fillers and wait files
