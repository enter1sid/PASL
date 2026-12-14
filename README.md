# PASL — Personal AI Smart Layer

PASL is a local-first, LLM-independent memory and context layer. It sits between you (or an MCP client such as Claude Desktop) and one or more LLM providers, stores what it learns about you, and injects the relevant parts into each request.

- **Local-first**: memories live in SQLite and LanceDB under `~/.personal-ai/`.
- **Provider independent**: Ollama, OpenAI, Anthropic and Gemini sit behind one `LLMService` interface.
- **Pluggable**: a CLI, a local web dashboard (port 1567) and an MCP server over stdio.

> Status: version `0.1.0`, early development (roadmap Phases 0–14 largely scaffolded). See [Known limitations](#known-limitations) before relying on it.

## Contents

- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Quick start](#quick-start)
- [Configuration](#configuration)
- [Architecture](#architecture)
- [Project layout](#project-layout)
- [Development and testing](#development-and-testing)
- [Known limitations](#known-limitations)
- [Further documentation](#further-documentation)

## Features

| Area | What it does |
|---|---|
| Memory | Typed memories (`preference`, `fact`, …) with confidence, importance, domain, source. SQLite is canonical; LanceDB is the semantic index. |
| Context engine | Retrieves relevant memories and compiles a provider-independent `CompiledContext` (profile, preferences, memories, constraints). |
| LLM layer | `LLMServiceFactory` plus Ollama, OpenAI, Anthropic, Gemini and a deterministic `Fake` provider for tests. |
| Routing and cache | `LLMRouter` picks local vs cloud; `ResponseCache` (SQLite, 24h TTL) avoids repeat calls; `CostTracker` estimates spend. |
| Event bus | Persistent, provider-independent events (`REQUEST_RECEIVED`, `CONTEXT_COMPILED`, …) with request tracing. |
| MCP server | JSON-RPC over stdio exposing memory/context tools and resources. |
| Dashboard | FastAPI + Jinja2 UI: overview, activity, request traces, memories. Secrets are redacted before rendering. |
| Security | API-key pattern redaction, path-traversal guard, input sanitisation, localhost-only binding. |

## Requirements

- Python **3.11+**
- Linux or macOS for `install.sh`; Windows via `install.ps1`
- Optional: [Ollama](https://ollama.com) for local models (default endpoint `http://localhost:11434`)
- Optional: API keys for OpenAI, Anthropic or Gemini

## Installation

### Scripted (recommended)

```bash
git clone https://github.com/enter1sid/PASL.git ~/PASL
cd ~/PASL
./install.sh
```

The script:

1. Verifies Python 3.11+.
2. Creates `~/.personal-ai/{config,memory,embeddings,cache,logs}`.
3. Creates a venv at `~/.personal-ai/venv` and runs `pip install .`.
4. Optionally saves API keys to `~/.personal-ai/.env`.
5. Writes a `pasl` wrapper to `~/.local/bin/pasl` (sets `PYTHONPATH` to this checkout's `src/` and loads `.env`).
6. Adds `~/.local/bin` and `PYTHONPATH` to your `.bashrc` / `.zshrc`.
7. Installs Ollama if it is missing.

If you prefer not to use git, download the ZIP from GitHub (**Code → Download ZIP**), extract it, and run `./install.sh` from that folder. Restart your terminal afterwards. Windows users run `.\install.ps1` in PowerShell. See [README_INSTALL.md](README_INSTALL.md).

Because the wrapper points at this checkout, **do not move or delete the repository** after installing.

### Manual (development)

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[test]"
python -m pasl.cli.main --help
```

### Uninstall

```bash
./uninstall.sh
```

This **deletes `~/.personal-ai/` including all stored memories**, the `pasl` wrapper, and the shell-rc lines the installer added.

## Quick start

```bash
pasl start                      # start runtime + dashboard in the background
pasl status                     # RUNNING / STOPPED (probes 127.0.0.1:1567)
pasl ui                         # open http://127.0.0.1:1567
pasl doctor                     # check config and Ollama reachability
pasl llm chat "What do I prefer?" --provider ollama --model llama3
pasl memory list
pasl stop
```

A full command reference with examples is in [docs/usage.md](docs/usage.md). Setup for each LLM client (Claude Desktop, Claude CLI, Codex, Ollama, Antimatter, ChatGPT) is in [docs/usage.md → Setup per LLM client](docs/usage.md#setup-per-llm-client).

## Configuration

Configuration is loaded in this priority order: **environment variables > config file > defaults**.

| Setting | Env var | Default |
|---|---|---|
| `home_dir` | `PASL_HOME_DIR` | `~/.personal-ai` |
| `port` | `PASL_PORT` | `1567` |
| `log_level` | `PASL_LOG_LEVEL` | `INFO` |
| `sqlite_path` | `PASL_SQLITE_PATH` | unset |
| `lancedb_path` | `PASL_LANCEDB_PATH` | unset |

- Config file: `~/.personal-ai/config/config.json` (or `pasl start --config-path <file>`).
- Provider keys: `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY` in `~/.personal-ai/.env`.

Data layout under `home_dir`:

```
~/.personal-ai/
├── config/config.json     optional settings
├── memory/personal.db     canonical memories (SQLite)
├── memory/events.db       persisted event history
├── embeddings/index/      LanceDB semantic index
├── cache/                 response cache
├── logs/runtime.log       background server log
├── pasl.pid               PID of the background server
└── .env                   provider API keys
```

## Architecture

```
User / MCP client
      │
      ▼
 Controller ──► Context Engine ──► Memory ──► SQLite (truth) + LanceDB (index)
      │
      ├──► Router ──► LLM Service Factory ──► Ollama | OpenAI | Anthropic | Gemini
      ├──► Response cache / cost tracker
      └──► Event Bus ──► Dashboard, traces, analytics
```

Boundary rules (from [docs/architecture.md](docs/architecture.md)): the core holds no provider-specific prompt logic, LLMs never query storage directly, and the controller obtains services only through the factory.

Request flow in `PASLController.handle_request`: sanitise input → extract memories from the query → compile context → route to a provider → check cache → call LLM → cache and cost-track → extract memories from the response → emit events at each stage.

## Project layout

```
src/pasl/
├── cli/          Typer CLI (entry: pasl.cli.main)
├── controller/   PASLController – request orchestration
├── context/      ContextCompiler, ContextRequest, CompiledContext
├── core/         config, security, runtime (lifecycle, state)
├── events/       EventBus, Event models, RequestTracer
├── llm/          interface, factory, registry, router, cache, analytics, providers/
├── mcp/          MCPServer (stdio), tool and resource handlers
├── memory/       Memory model, manager, extractor, retriever
├── storage/      sqlite/ and lancedb/ managers
└── ui/           FastAPI dashboard, templates, static assets
docs/             architecture, contracts, development rules, roadmap, usage
tests/            unit/, integration/, contract/, e2e/
install.sh · install.ps1 · uninstall.sh · integrate.sh
```

`build/` and `src/pasl.egg-info/` are build artefacts.

## Development and testing

The project follows strict TDD ([docs/development-rules.md](docs/development-rules.md)): no implementation without tests, existing tests are never edited to make code pass, tests use temp directories and must never touch `~/.personal-ai/`, and LLM tests use `FakeLLMService`.

```bash
pip install -e ".[test]"
pytest                          # whole suite (testpaths = tests)
pytest tests/unit               # unit only
pytest tests/e2e                # vertical slice
pytest --cov=pasl               # coverage
python verify_phase_0.py        # Phase 0 sanity check (expects .venv/bin/pytest)
```

## Known limitations

These were found by reading the code; they are accurate for this snapshot.

- **Embeddings are a placeholder.** Runtime and CLI construct `MemoryManager` with `embedding_fn=lambda x: [0.0]*128`, so every vector is identical and "semantic" search does not actually rank by meaning. Retrieval order is effectively confidence × importance.
- **Cloud providers need an API key at construction.** `OpenAIService`, `AnthropicService` and `GeminiService` require `api_key`, but `LLMServiceFactory.get_service` calls `service_cls()` with no arguments, so selecting them through the factory raises `TypeError`. The `.env` keys are exported by the wrapper but not read by the providers. Ollama and Fake work out of the box.
- **Router defaults to OpenAI** for long or "complex" queries, which is affected by the point above.
- **CLI gaps**: `llm add`, `llm remove`, `update` and `uninstall` are stubs; `memory` has only `list` and `search` (no add/delete).
- **MCP**: `get_project_context` and the `user://profile` / `user://projects` resources return placeholders. The stdio implementation is simplified rather than a full MCP SDK server.
- **Memory extractor is keyword-based** (`prefer`, `like`, `hate`, `dislike`, `want`, `always`) and stores the entire message as the memory.
- **`SecurityManager.sanitize_input` strips `;` and backticks**, which will alter code snippets sent to the controller.
- **Dashboard `status`/`doctor` checks** probe fixed ports (1567, 11434) and ignore `PASL_PORT`.
- **`.gitignore` only lists `.venv/`**; `__pycache__`, `build/` and `.pytest_cache` are currently tracked or untracked noise.

## Further documentation

- [docs/usage.md](docs/usage.md) — CLI, dashboard, MCP and programmatic usage
- [docs/architecture.md](docs/architecture.md) — components and boundaries
- [docs/contracts.md](docs/contracts.md) — LLM, memory, context and event contracts
- [docs/development-rules.md](docs/development-rules.md) — TDD rules
- [docs/roadmap.md](docs/roadmap.md) — phased plan
- [README_INSTALL.md](README_INSTALL.md) — installer notes
