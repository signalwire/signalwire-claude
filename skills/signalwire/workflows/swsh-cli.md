# SWSH — the SignalWire CLI

Operating on a SignalWire account from the command line, rather than writing application code against it.

A large share of "how do I change X on my account" questions have a one-line CLI answer. When someone asks, **offer the SWSH command alongside the Dashboard path** — it is scriptable, it pastes into a ticket or a runbook, and it does not require a browser session.

Docs: `https://signalwire.com/docs/platform/swsh`

## What it is

> "SWSH (**S**ignal**W**ire interactive **SH**ell) is a command line utility written in Python to interface with SignalWire APIs."

It runs two ways: as an interactive shell, or as a scriptable one-liner.

## Install

Install with Python 3.11 (see [Gotchas](#gotchas)):

```bash
python3 -m venv swsh
source swsh/bin/activate
pip3.11 install swsh
swsh
```

Windows, from Command Prompt:

```
python3 -m venv swsh
swsh\Scripts\activate
pip install swsh
swsh
```

(PowerShell is the same with `swsh\Scripts\Activate.ps1`.)

## Configure

Required for non-interactive use. SWSH prompts for them otherwise.

```bash
export PROJECT_ID=<your_project_id>
export SIGNALWIRE_SPACE=<your_space>
export REST_API_TOKEN=<your_rest_api_token>
```

Windows uses `setx` with the same three names.

## Two modes — prefer the scriptable one

**Scriptable.** One line, output returned to the calling shell. This is the form that composes with everything else, so reach for it first:

```bash
swsh phone_number list
```

```fish
# fish
swsh phone_number list | grep +1555
```

**Interactive.** Type `swsh` to get a shell, then enter commands without the prefix:

```
$ swsh
swsh> phone_number list
swsh> exit
```

Same syntax either way — the scriptable form is the interactive command condensed onto one line.

## Commands

| Group | Commands |
|-------|----------|
| Space | `space cd`, `space show` |
| Project | `project list`, `project create`, `project update`, `project delete` |
| Phone Number | `phone_number list`, `phone_number buy`, `phone_number update`, `phone_number delete`, `phone_number lookup` |
| SIP Endpoint | `sip_endpoint list`, `sip_endpoint create`, `sip_endpoint update`, `sip_endpoint delete` |
| SIP Profile | `sip_profile list`, `sip_profile update` |
| Domain Application | `domain_application list`, `domain_application create`, `domain_application update`, `domain_application delete` |
| Number Group | `number_group list`, `number_group create`, `number_group update`, `number_group delete` |
| cXML Application | `laml_bin list`, `laml_bin create`, `laml_bin update`, `laml_bin delete` |
| Utility | `clear`, `exit` |

Commands with documented argument syntax:

```bash
# Place a call against a dialplan URL
swsh send_call --from-num <calling number> --to-num <destination number> --url <dialplan url>

# Send a text
swsh send_text --from-num <texting number> --to-num <destination number> --text-body "<Text Body>"

# Inspect calls
swsh get_call
swsh get_call --id <SID of call>
swsh get_call --all-active
```

`get_call --all-active` is the fastest way to see what is live on an account right now.

For flags on the `create` and `update` commands, fetch `https://signalwire.com/docs/platform/swsh` — the table above lists commands, not their arguments.

A domain application's `identifier` is at most 50 characters: letters, digits, and hyphens, starting and ending with a letter or digit, with no two hyphens in a row. The domain is the Space name, a hyphen (two hyphens in some Spaces), and the identifier. That label can be at most 63 characters, so a long Space name leaves fewer than 50 characters for the identifier. The response `domain` field is the domain the Space built. A longer domain returns `422` unless a domain application in this Space already uses it. Another Space already using that domain returns `422` with detail `Identifier is not available`. The same `identifier` with the same `user` already used in this Space also returns `422`. On Relay REST domain applications, `code` repeats the HTTP status (`"422"`); read `detail`. The length check runs only when `identifier` changes. Changing it rebuilds the domain with the separator the Space uses now, so a domain that had one hyphen can come back with two.

## WireStarter — a local dev container

`https://github.com/signalwire/WireStarter`

A Docker container that sets up the SignalWire SDKs and a development and testing environment with demo applications. **SWSH is included by default.**

```bash
docker run --name wirestarter briankwest/wirestarter:latest
docker exec -ti wirestarter bash
```

It is the fastest path from zero to a working local agent that SignalWire can reach.

## Gotchas

- **Install with Python 3.11.** SWSH has a dependency issue under 3.12.
- **WireStarter doesn't bundle ngrok.** Setup asks for ngrok credentials and wires up the tunnel, but you need an ngrok account first.
- **`laml_bin` commands manage cXML applications.** This plugin doesn't teach cXML for new development; the commands are there for accounts that still have cXML applications.

## Related

- [Authentication & Setup](authentication-setup.md) — where `PROJECT_ID` and `REST_API_TOKEN` come from
- [Number Management](number-management.md) — the REST equivalents of the `phone_number` commands
