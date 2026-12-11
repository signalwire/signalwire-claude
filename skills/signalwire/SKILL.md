---
name: signalwire
description: Use when building telephony, messaging (SMS, MMS, or RCS), or video applications; implementing voice AI agents; adding real-time AI coaching or call observation (ai_sidecar) to live calls; working with SWML call flows; debugging webhook callbacks or call state issues; setting up real-time WebSocket communication; encountering authentication 401/403 errors; gating a SWAIG function with a semantic gate; or troubleshooting SWAIG function errors - provides REST API patterns, SDK examples, and production-tested workflows for modern SignalWire communication systems
---

# SignalWire

## ⚠️ AVOID Deprecated APIs

SignalWire maintains compatibility APIs (LAML/CXML) that should NOT be used for new development:
- **LAML** endpoints (`/laml/`) → Use REST API (`/api/calling/`, `/api/video/`)
- **CXML** (XML markup) → Use SWML (YAML/JSON)

This skill documents ONLY modern APIs: REST with JSON, SWML, Relay SDK, AI Agents SDK.

## Code Governs, the Prompt Guides

Code owns the conversation's steps, its data, and its rules. The model handles intent and phrasing: what the caller wants, and how to say the reply. A prompt guides. It cannot enforce. Treating the prompt as the safety mechanism is prompt and pray. Put anything that must happen on every call in code — identity checks, prices, and whether a charge, transfer, or hangup runs. Code decides what happens once the tool runs. The model still chooses when to call it. Leave the model the judgment calls you cannot write as a procedure.

See [Patterns](workflows/ai-agent-patterns.md).

## Read the Live Docs

SignalWire's documentation is machine-readable. Append `.md` to any page URL under `https://signalwire.com/docs` to get clean Markdown, or send `Accept: text/markdown`.

Start from `https://signalwire.com/docs/llms.txt` for the root index, or go straight to a product index:

| Index | Covers |
|-------|--------|
| `/docs/swml/llms.txt` | SWML methods and the `ai` verb |
| `/docs/apis/llms.txt` | REST APIs, calling commands, webhook payloads |
| `/docs/server-sdks/llms.txt` | Server SDKs and their guides |
| `/docs/platform/llms.txt` | Voices, TTS engines, SWSH, changelog |
| `/docs/browser-sdk/llms.txt` | Browser SDK v4 |

The root index warns that it is "an orientation page and directory, not an exhaustive list" — check the product index before concluding a page does not exist.

**Prefer fetching the live page over this skill's bundled reference** when the question is about an exact parameter name, a default, or an endpoint path. This skill is a snapshot; the docs are not.

If you cannot fetch URLs in this environment, answer from the bundled reference and say which detail the user should confirm against the live page.

There is also a changelog at `/docs/platform/changelog` (append `.rss` for a feed) covering new capabilities, changed defaults, and deprecations. Defaults in particular have moved more than once — see the voice default in [Voice AI](workflows/voice-ai.md).

## The SignalWire MCP Server

When the SignalWire MCP server (`https://mcp.signalwire.com/mcp`) is connected, use its tools to search and read the docs, pick a product for a goal, start from a verified SWML or cXML scaffold, and map an error to its likely causes. `search` runs over a recent snapshot of the docs, so for an exact parameter name or default, read the page itself with `reference` or as described in [Read the Live Docs](#read-the-live-docs). The plugin bundles the server, registered as `signalwire`, so the documentation tools need no setup; in other hosts, the user adds it: https://signalwire.com/docs/platform/mcp-server

The server's documentation tools read public docs only and need no token. The server also serves this skill over the MCP Skills extension. A client that supports the extension finds the skill with `skills/list` and reads it with `resources/read`; the skill needs no credentials, and `health` reports it under `skills`. Its account tools (listing numbers and logs, sending messages, buying numbers, changing routing) are listed on every connection, including the bundled one, but they work only when the user connects the server with an API token for one project. Without a token, each call returns an error, so call them on the token's entry.

- **Connecting.** The user adds that connection themselves, with a token scoped to what they want Claude to do: https://mcp.signalwire.com. Don't ask for the token in the conversation. If the user pastes one, tell them to revoke it and create another. With the plugin, the user names that entry after the project (for example `signalwire-prod`), not `signalwire`. That name is the plugin's skill, and a server registered under it lists the skill under that same identifier.
- **Which project.** Each connection reaches only its token's project. Before the first change, call `account_overview` and tell the user which Space and project you're about to act on.
- **Confirming writes.** Write tools return a preview and act only when called again with `confirm: true`. Show the user the preview and get their yes before confirming.

## With or Without a Terminal

What you can do with the skill depends on whether you can run commands and write files.

- **You can run commands** (Claude Code, Cowork on the user's machine): write the files, run the code, use `swaig-test` and `swsh` yourself, and verify before reporting.
- **You cannot** (chat): give complete, copy-paste-ready SWML, code, and commands, tell the user where each piece goes (file name, Dashboard page, or terminal), and say what output to expect so they can tell whether it worked. Don't describe a step as done when the user still has to run it.

## SignalWire Technologies Quick Reference

| Technology | Use When | Format/Protocol |
|------------|----------|-----------------|
| **REST APIs** | Trigger actions from backend, query state | HTTP + JSON |
| **SWML** | Define call flows, IVR, AI interactions | YAML/JSON documents |
| **Relay SDK** | Real-time WebSocket control | JavaScript/Python |
| **AI Agents SDK** | Build voice AI agents | Python decorators |
| **Call Fabric** | Route between subscribers/resources | WebSocket framework |
| **SWAIG** | AI agent calls server-side functions | HTTP POST to your endpoint |

## Practical Knowledge from Production

This skill combines technical API documentation with practical implementation guidance from real-world SignalWire deployments. Each workflow file includes:

- **Best Practices** - Production-tested techniques and patterns
- **Common Patterns** - Real-world implementation examples
- **Anti-Patterns** - What NOT to do, mistakes to avoid
- **Production Tips** - Deployment, monitoring, and testing insights
- **Real-World Examples** - Complete working patterns from live applications

These insights come from analysis of 89 SignalWire training videos, LiveWire sessions, and production deployments.

## Workflows by Use Case

**Getting Started:**
- [Authentication & Setup](workflows/authentication-setup.md) | [Number Management](workflows/number-management.md) | [SWSH CLI](workflows/swsh-cli.md)

**Voice Calls:**
- [Outbound Calling](workflows/outbound-calling.md) | [Inbound Handling](workflows/inbound-call-handling.md) | [Call Control](workflows/call-control.md)

**AI Voice Agents:** Start with [Voice AI](workflows/voice-ai.md) overview
- **SDK:** [Basics](workflows/ai-agent-sdk-basics.md) | [Prompting](workflows/ai-agent-prompting.md) | [Functions](workflows/ai-agent-functions.md) (including [semantic gates](workflows/ai-agent-functions.md#semantic-gates)) | [Deployment](workflows/ai-agent-deployment.md)
- **Conversation Feel:** [Turn Taking](workflows/ai-agent-turn-taking.md) - when the agent decides you stopped talking; fixes interrupting and dead air
- **Text Chat:** [AI Agent Chat](workflows/ai-agent-chat.md) - reach the same agents by text over JSON-RPC
- **AI Sidecar:** [Real-time agent coaching](workflows/ai-sidecar.md) - AI observer that coaches a human agent (never speaks on the call)
- **Best Practices:** [Patterns](workflows/ai-agent-patterns.md) | [Error Handling](workflows/ai-agent-error-handling.md) | [Security](workflows/ai-agent-security.md) | [Testing](workflows/ai-agent-testing.md) | [Debug Webhooks](workflows/ai-agent-debug-webhooks.md)

**Other:**
- [Messaging (SMS, MMS, RCS)](workflows/messaging.md) | [Video](workflows/video.md) | [Fabric & Relay](workflows/fabric-relay.md) | [Webhooks & Events](workflows/webhooks-events.md)

**SWML Method Reference:** [All SWML methods](workflows/swml-methods.md) - complete method catalog including queuing, conferencing, AMD, fax, transcription, streaming, taps, payment, control flow, Messaging SWML (`reply` to SMS, MMS, and RCS), and variable syntax

## Quick Start Patterns

**Authentication:** HTTP Basic Auth with Project ID (username) + API Token (password)

**Space URL:** All API requests go to `https://{space-name}.signalwire.com`

**SWML Variables:** `%{call.from}`, `%{call.to}`, `%{params.custom_field}`, `%{vars.my_variable}` (`%{args.x}` is SWAIG-only, inside `ai` function contexts)

**Webhooks:** HTTP POST with JSON (`call_id`, `call_state`, `from`, `to`, `direction`)

**Errors:** A failed REST call returns an HTTP status and an `errors` array. Iterate every item. Most `/api/*` routes use `{type, code, message, attribute, url}`, and `code` is the error name. Most `/api/relay/rest` routes use `{detail, status, title, code}`, and `code` repeats the HTTP status as a string, such as `"422"`. Read `detail` for the cause. Campaign Registry uses the first shape. A bad credential or a token missing the required scope gets `401` with a plain-text `Unauthorized` body, not JSON. The Compatibility API (`/api/laml/2010-04-01`) returns one object, `{code, message, more_info, status}`. SWML logs to Dashboard.

## Key Concepts

**Call States:** queued → initiated → created → ringing → answered → ending → ended (may skip some, such as answered). `ended` is the final status of every placed call; `end_reason` on that callback says why (`busy`, `noAnswer`). `failed`, `canceled`, and `completed` mean the call was never placed and send no callback.

**SWML Sections:** `main` (required entry point) | `execute` (call + return) | `transfer` (goto)

**Resources:** Subscribers, AI Agents, SWML Scripts, Video Rooms, SIP Gateways, Relay Apps (created via Dashboard or REST API)

## Critical Pattern: Loop Protection

SWML menu loops (`prompt` + retry) can trap callers. Use `goto` with its built-in `max` jump limit. `max` is also bounded by a per-call limit of 32 combined `transfer` and `goto` jumps (8 in a row without caller interaction). Past that the call is hung up, not fallen through.

```yaml
- label: menu
- prompt:
    play: "say:Press 1 for sales, 2 for support"
- switch:
    variable: prompt_value
    case:
      "1":
        - transfer: { dest: sales }
      "2":
        - transfer: { dest: support }
    default:
      - goto: { label: menu, max: 3 }  # retry cap prevents infinite loop
- play:
    url: "say:We didn't receive valid input. Goodbye."
- hangup: {}
```

For complete patterns, see [Inbound Call Handling](workflows/inbound-call-handling.md).

## AI Agents SDK Reference

**IMPORTANT:** For AI agent tasks, start with [Voice AI](workflows/voice-ai.md) - it covers 90% of use cases with examples and best practices.

**Only load reference docs for:** Complete API parameters, advanced features (Contexts/Steps, Prefabs), platform-specific deployment (Lambda/GCF/Azure), or debugging production issues.

See [Voice AI workflow](workflows/voice-ai.md) "When to Pull Additional Documentation" section for detailed guidance on when to use each reference document.

## Finding the Right Workflow

**New to SignalWire?** → [Authentication & Setup](workflows/authentication-setup.md)

**Changing something on an account (numbers, SIP, projects)?** → [SWSH CLI](workflows/swsh-cli.md) — usually a one-liner

**Building AI voice agent?** → [Voice AI](workflows/voice-ai.md)

**Answer needs a slow reasoning model?** → [Slow reasoning behind a tool](workflows/ai-agent-patterns.md#slow-reasoning-behind-a-tool)

**Agent interrupts callers, or leaves dead air?** → [Turn Taking](workflows/ai-agent-turn-taking.md)

**Coaching a live human agent with AI?** → [AI Sidecar](workflows/ai-sidecar.md)

**Making/receiving calls?** → [Outbound Calling](workflows/outbound-calling.md) or [Inbound Handling](workflows/inbound-call-handling.md)

**Debugging webhooks/callbacks?** → [Webhooks & Events](workflows/webhooks-events.md)

**Voice AI agent billing or metering question?** → [Voice AI](workflows/voice-ai.md) "AI Billing & Metering"

**Need real-time control?** → [Fabric & Relay](workflows/fabric-relay.md)

## Additional Resources

- Main Documentation: https://developer.signalwire.com/
- GitHub Examples: https://github.com/signalwire
- Server SDKs (10 languages, one package each): https://signalwire.com/docs/server-sdks
- Dashboard: `https://{your-space-name}.signalwire.com`
