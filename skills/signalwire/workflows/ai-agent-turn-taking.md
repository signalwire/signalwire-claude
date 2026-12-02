# AI Agent Turn Taking

How an AI agent decides the caller has finished speaking. This governs whether the agent interrupts people or leaves dead air, and it is the first thing to reach for when an agent "feels wrong" on a call. Callers cut the agent off, or backchannels stop it? [Interruptions (barge-in)](#interruptions-barge-in).

`params.enable_turn_detection` (alias `turn_detection`) is a string or boolean. Values: `both` (default), `punct_only`, `acoustic_only`, `off`. `true` is `both`; `false` is `off`. Docs: https://signalwire.com/docs/swml/reference/calling/ai/params

## How End-of-Turn Is Actually Decided

Two independent layers:

**FIRE** — "the turn looks done, commit it." Two signals are fused:

- the recognizer's sentence-terminal punctuation, and
- a local acoustic model that reads prosody.

Plain silence detection (voice activity detection, or VAD) is the fallback when fusion does not fire.

**HOLD** — "wait, more is coming." A veto panel can suppress a fire. Its sources are independent and OR'd together: the turn holds while *any* of them holds.

A turn commits when FIRE fires and no veto holds. Every hold is bounded, so a held turn always commits eventually — a stuck veto cannot strand a caller.

**The veto panel only runs when turn detection is on.** With `turn_detection: off`, the caller owns end-of-turn entirely through the silence timer and none of the hold logic applies.

## What Holds a Turn Open

Worth knowing, because it tells you which problems are already solved and which need tuning:

- **Grammatical incompleteness.** A neural check on the transcript tail holds while the tail is an incomplete thought. "What is the weather in" does not commit.

- **A number still being dictated.** Holds while a digit run is bare and growing, and releases the moment it resolves to a recognized entity — a phone number that validates, an email that assembles to `local@domain.tld`. Real number dictation pauses four to five seconds between groups, which no acoustic model can distinguish from a turn end, so this covers the gaps. The latency cost is near zero, because a validated entity commits fast.

- **A spelled sequence.** Holds while the tail is a run of three or more single letters and number words containing at least one letter. Spelled words, confirmation codes, UUIDs read aloud.

- **Mid-thought prosody.** Holds while the acoustic model reads the audio just past the last word as mid-list or mid-sentence. "One." spoken as a digit in a list sounds very different from "Yeah." spoken as an answer, and this signal is language-agnostic.

Release is confidence-scaled: an ambiguous hold is cut loose quickly, a clearly incomplete tail waits longer. A false hold therefore costs close to nothing.

## `turn_detection` — the mode switch

`params.enable_turn_detection`, also accepted as `params.turn_detection`. String or boolean:

| Value | Behavior |
|-------|----------|
| `both` | **Default.** Punctuation and the acoustic signal. `true` is an alias. |
| `punct_only` | Punctuation alone ends the turn. |
| `acoustic_only` | The acoustic signal alone ends the turn. `turn_detection_min_length` and `turn_detection_timeout` have no effect. |
| `off` | Neither signal. The agent waits out `end_of_speech_timeout` silence. `false` is an alias. |

**Turn detection is on by default.** An agent config that omits the parameter gets `both`.

```yaml
- ai:
    prompt:
      text: "You are a customer service agent."
    params:
      turn_detection: both        # the default; state it if you care
      end_of_speech_timeout: 700
```

## The One Knob to Tune

**`end_of_speech_timeout` is the user-facing knob. Everything else derives from it.**

It measures audio silence, and it means the same thing whether turn detection is on or off. Turn detection does not replace it — it commits *earlier* than the timeout when it is confident. Default 700 ms.

Diagnosing from symptoms:

| Symptom | Do this |
|---------|---------|
| Agent interrupts callers, or cuts them off mid-sentence | Raise `end_of_speech_timeout`. If your callers dictate numbers, addresses, or spellings, first confirm turn detection is **on** — the digit and spelling holds only exist in that path. |
| Agent is slow to respond after the caller stops | Confirm `turn_detection` is not `off`. `both` is what makes it fast; `off` waits out the full silence timer every time. |

**Reach for the advanced knobs last**, and only against a specific measured problem.

## Advanced Knobs

`turn_detection_min_length` and `turn_detection_timeout` tune `both` and `punct_only`. They have no effect when turn detection is `off` or `acoustic_only`.

| Param | Default | Meaning |
|-------|---------|---------|
| `turn_detection_min_length` | `0` (0–1000) | Minimum transcript characters before punctuation alone can end the turn. In `both`, the acoustic signal can still end a short complete reply such as "Yes." |
| `turn_detection_timeout` | value of `end_of_speech_timeout` (0–10000; `0` uses that default) | Milliseconds to wait after deciding the turn ended before finalizing the transcript. A partial inside the window cancels the decision. Values below `500` degrade accuracy. Lowering it does not make the agent answer faster. |

## Choosing a Recognizer

`params.provider` selects the ASR backend. Leave it unset to keep the default backend.

`params.openai_asr_engine` selects the ASR engine and model. Documented default `deepgram:nova-3`. Common documented values include `deepgram:nova-2` and `deepgram:nova-3`.

## What Not to Promise

The neural components of the veto panel depend on model bundles being present on the node handling the call. **When a bundle is absent, the corresponding veto silently never holds** rather than erroring.

So describe veto behavior as what the platform does, not as a guarantee. Do not write an example whose correctness depends on a hold firing — an agent that only collects a phone number correctly because the digit hold caught the pause between groups is an agent that will sometimes fail. Validate the collected value and re-prompt.

## Interruptions (barge-in)

Barge-in is decided by the platform from the speech events, before the model sees anything, while playback is still going out. A prompt line like "if the user interrupts, stop talking" cannot stop that audio. Tune it with `ai` params, not the prompt. Set them on SWML `params`, with Python `set_params` or `set_param`, or with TypeScript `setParams`. The public params page omits or overstates several of these interactions.

`barge_min_words` is the number of words that must be input before barge triggers. `0`, the default, turns the word count off. Allowed values are `0` or `1`–`99`; any other value is ignored. `barge_match_string` is a regex the transcript must match to barge. Setting it turns `transparent_barge` off even when `transparent_barge` is `true`, so the window in [Transparent Barge](ai-agent-prompting.md#transparent-barge) no longer applies. `acknowledge_interruptions` and `interrupt_prompt` only take effect in that mode. With both set, an utterance barges if it has at least `barge_min_words` words or matches the regex.

`params.ignore_backchannels` defaults to `true`. A bare acknowledgement the caller says over the agent's speech — "mm-hmm", "uh-huh", "yeah", "okay", "right", "got it" — does not interrupt and is not a turn. "Yes", "no", "stop", and "wait" are never acknowledgements, and "Yeah, but…" barges as usual. Over the agent's speech means the caller began while the agent's audio was playing, or during the audio just before it, such as a filler. Speech begun in a silence between those stretches, or before the agent's first audio, is not speech over the agent, so that acknowledgement is a turn. An acknowledgement said into silence is a turn as well. During a reply that a `no_barge_next_response` action protects, the acknowledgement is held until the reply has played, and then it is the caller's answer. "Okay", "alright", and "right" said over the end of a question the agent is still finishing are ignored. Set `ignore_backchannels` to `false` to treat acknowledgements as speech. Each ignored acknowledgement adds a system-log entry with `action: "backchannel"` to the call log.

`enable_barge` defaults to `complete,partial`. `false` disables barging. A partial transcript that passes the barge checks while the model request is still out, before any of the reply has played, cancels that request, and none of the reply plays. `barge_min_words`, `barge_match_string`, and `barge_functions` apply as they do while the agent speaks. Under transparent barge, only a statement begun inside the window cancels the request; one begun later is the caller's next turn, and the reply plays first.

`barge_functions` defaults to `false`. While it is false, functions are not executed if the caller is speaking. A function's filler holds the caller's words back while it is playing or queued, and neither keypad input nor `interrupt_on_noise` cuts that filler. Once the calls have returned and no filler or `say` is left, the reply after them can be barged. Under transparent barge, a turn whose function ran is kept. A function has run once its call was sent; a call a semantic gate blocked, or that names no available function, did not run. With `barge_functions` true, a turn that transparent barge discards also loses its tool calls and results: actions queued with `post_process` do not run, and a call that had not run yet is dropped.

`interrupt_on_noise` (default off) stops playback after sustained sound longer than 1 second. The 1-second threshold can't be changed, and the sound does not have to be recognized as words, so background conversation or music can interrupt. It ignores `enable_barge`, `barge_min_words`, and `barge_match_string`, and it interrupts a static greeting even when `static_greeting_no_barge` is `true`. With `barge_functions` off, it does not cut a function's filler. Leave it off if you rely on those filters. `end_of_speech_timeout` is the silence that ends the caller's utterance.

`params.noisy_line_ms` defaults to `4000` (allowed `0`–`600000`; `0` turns the notice off; a duration string is accepted). The agent says, in the language of the conversation, that it seems very noisy on the caller's side, that it might have trouble hearing them, and asks whether they can make it a little quieter. Sustained loud audio with no words is counted from a baseline taken 1 second after the agent stops speaking. Once the count passes this value, while the agent is not speaking and no request is out, the model's next turn gives the notice, unless the caller has said something since. It is given again only after the caller has said words and the count has passed the threshold again. A turn that ended with no words over noise filling most of it, or with noise after its last words, also gets the notice: on its own when the turn had no words, or inside the reply when it had words. That one repeats only after a turn that was not noisy. Loud audio never ends, holds, or re-asks a turn. The notice needs a recognizer that reports line loudness. Each notice adds a system-log entry with `action: "noisy_line"` to the call log.

`static_greeting_no_barge: true` stops speech from interrupting the static greeting. What the caller says during the greeting is kept and answered after it finishes. A DTMF key press still interrupts the greeting, and so does `interrupt_on_noise`. With `false` (the default), the greeting stops once the caller finishes speaking over it, ignoring `barge_min_words`, `barge_match_string`, and `enable_barge`, which apply only after the greeting. A greeting the model generates follows the normal barge filters.

Cut in with one word, then three, then a full sentence. Talk over the greeting. Say "mm-hm" while the agent reads a list. Change one setting at a time and listen to the recordings.

## Latency Is a Sum

The pause the caller hears is the sum of what is still on the path: audio transport, the turn decision, speech recognition, the language model, speech synthesis, and each vendor hop. Streaming overlaps some of those stages. It does not remove a hop. Inside inference and synthesis, model choice dominates: picking a slow model costs more than moving synthesis from the slowest engine to the fastest.

Tool turns are the ones that feel slow, because the agent goes quiet while the tool runs. Per-function `fillers` are a per-language dict. They play when the tool is called and cover only that moment. For a long call use a wait script or a looped `wait_file`. Neither makes the tool faster.

`params.target_first_segment_ms` (default `200`, range `0`–`5000`) is how long the model's first words can take before a filler plays to cover the wait. Under transparent barge, that filler does not hold the caller's words back. Separately, when the model has sent nothing for 3 seconds after a request, the agent plays one thinking filler from the current language's `speech_fillers` (or `multilingual.fillers`). After that filler has played, the `target_first_segment_ms` filler stays silent, so the caller never hears both. The 3-second filler plays once per request, retries included, and also right after a function call. It does not play while the agent is paused, after the caller's words have cut the request, or when the language has no thinking fillers. Its timing cannot be changed.

Turn settings belong in code. `end_of_speech_timeout` is how much silence closes a turn. `barge_min_words` is how many words count as an interruption. Set them with `set_params`. Steps have no params of their own. `end_of_speech_timeout` can change mid-call with `FunctionResult.set_end_of_speech_timeout()`, so a step that collects an account number can allow more silence than a yes or no. A longer timeout does not replace checking the collected value and asking again. A prompt cannot hold the floor open: the turn boundary is decided before the model sees text.

[latency_checker](https://github.com/signalwire/latency_checker) measures a recording from the end of the caller's speech to the agent's first audio, on any platform. The post-prompt call log reports that gap as `acoustic_latency`. See [Per-turn call log fields](ai-agent-debug-webhooks.md#per-turn-call-log-fields).

## Related

- [Voice AI](voice-ai.md) — agent overview and voice selection
- [AI Agent Prompting](ai-agent-prompting.md) — prompt structure
- [reference/sdk/agent-base.md](../reference/sdk/agent-base.md) — full `params` list for the SDK
