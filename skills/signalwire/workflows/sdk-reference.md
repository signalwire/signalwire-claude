# SDK Reference

Where to look up a SignalWire SDK's classes, methods, and parameters, per language. Use these instead of reading the SDK's source.

## Finding the SDK and Its Version

Look for the package in the project's dependency file, and use the version it pins or locks. That version decides which docs are right.

| Language | Package | Look in |
|----------|---------|---------|
| Python | `signalwire-sdk` | `pyproject.toml`, `requirements*.txt`, `uv.lock`, `poetry.lock` |
| TypeScript | `@signalwire/sdk` | `package.json`, lockfile |
| Browser | `@signalwire/js` | `package.json`, lockfile |
| Go | `github.com/signalwire/signalwire-go/v3` | `go.mod` |
| Ruby | `signalwire-sdk` | `Gemfile`, `Gemfile.lock` |
| Java | `com.signalwire:signalwire-sdk` | `pom.xml`, `build.gradle` |
| C# / .NET | `SignalWire.Sdk` | `*.csproj` |
| PHP | `signalwire/sdk` | `composer.json`, `composer.lock` |
| Perl | `SignalWire` | `cpanfile` |
| Rust | `signalwire-sdk` | `Cargo.toml`, `Cargo.lock` |
| C++ | built from `signalwire-cpp` | the vendored copy or submodule |

A Python project that imports `signalwire_agents` uses the older `signalwire-agents` package. Its replacement is `signalwire-sdk`; see [SDK Basics](ai-agent-sdk-basics.md#naming-changes-from-the-older-python-package).

## Where the Reference Is

Start with the [SignalWire MCP server](../SKILL.md#the-signalwire-mcp-server) when it's connected. Use the language's own source when the MCP isn't connected or doesn't have the page.

The MCP holds the reference for Python, TypeScript, and the Browser SDK. It doesn't have one for Go, Ruby, Java, C#, PHP, Perl, C++, or Rust. For those languages, ask the MCP only about what's the same in every language: SWML, the `ai` method's parameters, and SWAIG. Get their classes and methods from the SDK's repository.

The docs site and the MCP describe the latest release. When the project pins an older version, prefer the language's own source, which can match that version.

### Python

- **MCP:** its `reference` tool with a page path such as `server-sdks/reference/python/agents/agent-base`, or its `search` tool.
- **The SDK's docs tool:** `sw-pydocs` installs with the SDK and reads the docs for the installed version. Run it from the project's environment (`uv run sw-pydocs`, or `sw-pydocs` with the virtualenv active):
  - `sw-pydocs`: where to start
  - `sw-pydocs topics`: every topic
  - `sw-pydocs api AgentBase.set_params`: a signature and its docstring
  - `sw-pydocs init --skill`: adds a note to `AGENTS.md` and installs a skill for it in the project
- **Without the MCP:** `https://signalwire.com/docs/server-sdks/reference/python`, read as Markdown ([Read the Live Docs](../SKILL.md#read-the-live-docs)).

### TypeScript

- **MCP:** its `reference` tool with a page path such as `server-sdks/reference/typescript/agents/agent-base`, or its `search` tool.
- **The SDK's docs tool:** `npx sw-tsdocs` in the project. It takes the same commands as `sw-pydocs`, including `init --skill`.
- **Without the MCP:** `https://signalwire.com/docs/server-sdks/reference/typescript`, read as Markdown.

### Browser SDK

- **MCP:** its `reference` or `search` tool. Pages cover v4 (the default) and v3. Match the major version of `@signalwire/js` in `package.json`. v3 pages are under `browser-sdk/v3/`.
- **Without the MCP:** `https://signalwire.com/docs/browser-sdk/llms.txt` for v4, or `https://signalwire.com/docs/browser-sdk/v3/llms.txt` for v3.

### Go

- **Go docs:** `go doc` on a package in the project, such as `go doc github.com/signalwire/signalwire-go/v3/pkg/agent`. It reads the version in `go.mod`. `https://pkg.go.dev/github.com/signalwire/signalwire-go/v3` has the same docs for the latest commit, which can be ahead of the project.
- **Repository docs:** `docs/api_reference.md` in `https://github.com/signalwire/signalwire-go`. The rest of `docs/` has guides for agents, contexts, DataMap, skills, and SWAIG.

### Ruby, Java, C# / .NET, PHP, Perl, Rust, C++

The reference is in each SDK's repository, at `https://github.com/signalwire/signalwire-<lang>`, where `<lang>` is `ruby`, `java`, `dotnet`, `php`, `perl`, `rust`, or `cpp`.

- `docs/api_reference.md` is the API reference.
- The rest of `docs/` has the guides: `agent_guide.md`, `contexts_guide.md`, `datamap_guide.md`, `swaig_reference.md`, `skills_system.md`, `configuration.md`, `security.md`.

Read the docs at the tag for the project's version, such as `v2.0.2`, when that tag exists: `https://raw.githubusercontent.com/signalwire/signalwire-<lang>/<tag>/docs/api_reference.md`. Docs on `main` can describe changes that aren't released yet. Some repositories are ahead of their published package, so if a method from `main` doesn't exist in the project, check the tag before deciding the code is wrong.

## When You Can't Find It

If neither the MCP nor the language's own source has what you need, tell the user which source you checked and which detail is missing. Then read the installed package's source for that one name, rather than guessing from another language's SDK. The SDKs share concepts, but method names, casing, and argument shapes differ by language.
