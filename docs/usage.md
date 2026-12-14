# PASL Usage Guide

How to run and use PASL day to day. For installation and an overview see the [README](../README.md).

## 1. Starting and stopping

| Command | Purpose |
|---|---|
| `pasl start` | Start the runtime and dashboard as a background process (default). |
| `pasl start --no-detach` | Run in the foreground; Ctrl+C to stop. Useful for debugging. |
| `pasl start --config-path FILE` | Use a specific config JSON file. |
| `pasl status` | Reports `RUNNING` if something accepts connections on `127.0.0.1:1567`. |
| `pasl stop` | Sends SIGTERM to the PID in `~/.personal-ai/pasl.pid`. |
| `pasl ui` | Opens the dashboard in your browser. |
| `pasl doctor` | Validates configuration and checks Ollama on `127.0.0.1:11434`. |
| `pasl logs` | Prints the last 20 events from the event bus. |

Background output goes to `~/.personal-ai/logs/runtime.log`:

```bash
tail -f ~/.personal-ai/logs/runtime.log
```

If `pasl start` says PASL is already running, it found a live PID in `pasl.pid`. A stale PID file is cleaned up automatically.

## 2. Chatting with an LLM

```bash
pasl llm chat "PROMPT" [--provider ollama] [--model llama3]
```

Defaults are `--provider ollama --model llama3`. The command retrieves relevant memories, prepends them to your prompt, and prints the model's reply.

```bash
# Local model
pasl llm chat "Suggest a weekend project" --provider ollama --model llama3

# List providers
pasl llm list      # ollama, openai, anthropic, gemini, fake
```

Provider notes:

- **ollama** needs a running Ollama server and the model pulled (`ollama pull llama3`).
- **fake** returns deterministic output and needs nothing; it is meant for tests and dry runs.
- **openai / anthropic / gemini** currently cannot be created through the factory without an API key argument (see README → Known limitations), so `llm chat` with these providers will report an error.

`llm add` and `llm remove` are placeholders and do nothing yet.

## 3. Working with memory

```bash
pasl memory list              # all memories: [type] content...
pasl memory search "editor"   # ranked relevant memories
```

Memories are created by:

1. The controller's extractor, when a message contains words such as *prefer, like, hate, dislike, want, always* — the whole message is saved as a `preference` (confidence 0.8, importance 0.7).
2. MCP clients calling the `store_memory` tool (see below).

The memory shape:

| Field | Notes |
|---|---|
| `id` | UUID, generated |
| `type` | e.g. `preference`, `fact`, `skill`, `decision`, `project` |
| `domain` / `subject` | optional grouping, e.g. `coding`, `project:myapp` |
| `content` | the text |
| `confidence`, `importance` | 0.0–1.0 (defaults 1.0 and 0.5) |
| `source` | e.g. `conversation`, `mcp_tool` |
| `created_at`, `updated_at`, `metadata` | bookkeeping |

There is no CLI command to add or delete memories yet; use MCP or the Python API.

## 4. Dashboard

Open `http://127.0.0.1:1567` (bound to localhost only).

| Page | Shows |
|---|---|
| `/` | Runtime state, uptime, total requests, memories created |
| `/activity` | Requests grouped by `request_id`, newest first |
| `/activity/{request_id}` | Ordered event trace for one request (404 if unknown) |
| `/memory` | All stored memories |

API-key-shaped strings (`sk-…`, `sk-ant-api03-…`, `AIza…`) are replaced with `[REDACTED]` before any page is rendered.

## 5. MCP server

Run PASL as an MCP server over stdio:

```bash
pasl mcp start
```

Logs go to stderr so stdout stays clean for JSON-RPC.

### Connect Claude Desktop

```bash
./integrate.sh claude-desktop
```

This edits the Claude Desktop config (`~/.config/Claude/claude_desktop_config.json` on Linux, `~/Library/Application Support/Claude/…` on macOS) to add:

```json
{
  "mcpServers": {
    "pasl": { "command": "/home/you/.local/bin/pasl", "args": ["mcp", "start"] }
  }
}
```

Restart Claude Desktop. Without `jq` the script falls back to a `sed` insert that can fail on complex configs; back up the file first and check the result.

For other MCP clients, register the same command and args.

### Other integrations

```bash
./integrate.sh ollama      # `ollama run <model> ...` routed through pasl llm chat (alias via ollama-smart)
./integrate.sh claude-cli  # claude-smart wrapper: pasl llm chat --provider anthropic
```

Both append an alias to your shell rc file. Note that `claude-cli` aliases `claude` to the wrapper, which shadows the real Claude CLI; remove the alias line from `~/.bashrc` / `~/.zshrc` to undo it.

### Setup per LLM client

Prerequisite for all: `pasl` is installed and on `PATH` (`which pasl`). PASL's MCP server is **stdio only**, so a client must be able to launch a local command.

| Client | Integration | Script support |
|---|---|---|
| Claude Desktop | MCP (stdio) | `./integrate.sh claude-desktop` |
| Claude CLI (Claude Code) | MCP (stdio) | manual (below); `integrate.sh claude-cli` is only a chat wrapper |
| Codex CLI | MCP (stdio) | manual |
| Ollama | `pasl llm chat` wrapper (no MCP) | `./integrate.sh ollama` |
| Antimatter | MCP (stdio) | manual |
| ChatGPT | not directly supported | none |

**Claude Desktop** — run `./integrate.sh claude-desktop`, then restart the app. See above for the config it writes.

**Claude CLI (Claude Code)** — register PASL as an MCP server (preferred over the `claude-smart` alias, which replaces the real CLI):

```bash
claude mcp add pasl --scope user -- "$(which pasl)" mcp start
claude mcp list        # pasl should show as connected
```

**Codex CLI** — either use the CLI or edit `~/.codex/config.toml`:

```bash
codex mcp add pasl -- "$(which pasl)" mcp start
```

```toml
[mcp_servers.pasl]
command = "/home/you/.local/bin/pasl"
args = ["mcp", "start"]
```

Restart Codex; `/mcp` inside a session lists connected servers.

**Ollama** — Ollama has no MCP support, so PASL wraps it instead. Make sure the server runs and the model is pulled, then:

```bash
ollama serve &
ollama pull llama3
./integrate.sh ollama && source ~/.bashrc
ollama run llama3 "What do I prefer?"     # now goes through pasl llm chat
```

This is single-shot (no interactive chat), and unknown subcommands fall through to `/usr/bin/ollama`. Without the alias, use `pasl llm chat "..." --provider ollama --model llama3`.

**Antimatter** — add the same stdio server to the client's MCP config (in its MCP/"Manage MCP servers" settings, raw config view):

```json
{
  "mcpServers": {
    "pasl": { "command": "/home/you/.local/bin/pasl", "args": ["mcp", "start"] }
  }
}
```

Reload the client and confirm `pasl` appears with its six tools. The config location and key names depend on the Antimatter version; check its MCP documentation if the above is not accepted.

**ChatGPT** — the ChatGPT app and web only accept *remote* MCP connectors (HTTPS URL), not local stdio commands, so PASL cannot be connected today. Options: use PASL's `openai` provider via `pasl llm chat --provider openai` (currently blocked by the API-key limitation in the README), or add an HTTP/SSE transport to the MCP server and expose it through a tunnel. The second is not implemented and would need authentication before exposing memories off-machine.

After connecting any client, verify with a prompt such as "search my memory for preferences" and check the call in the dashboard (`pasl ui` → Activity).

### Tools

| Tool | Arguments | Returns |
|---|---|---|
| `get_user_context` | `user_id?`, `session_id?`, `query?` | `profile`, `preferences`, `relevant_memories`, `constraints` |
| `search_memory` | `query`, `limit?` (default 5) | list of memory objects |
| `get_memory` | `memory_id` | memory object or null |
| `store_memory` | `content`, `memory_type?` (default `fact`), `domain?` | new memory id |
| `update_memory` | `memory_id`, `content`, `importance?` | boolean |
| `get_project_context` | `project_id` | placeholder response |

Example call (JSON-RPC, one request per line on stdin):

```json
{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"store_memory","arguments":{"content":"Prefers concise answers","memory_type":"preference","domain":"coding"}}}
```

### Resources

| URI | Content |
|---|---|
| `user://preferences` | all `preference` memories |
| `runtime://status` | state, uptime, error |
| `user://profile`, `user://projects` | placeholders |

Every MCP request and tool call is recorded on the event bus (`REQUEST_RECEIVED`, `TOOL_STARTED`, `TOOL_COMPLETED`, `ERROR`) and is visible in the dashboard.

## 6. Configuration recipes

```bash
# Different port / data directory (env overrides file)
PASL_PORT=1600 PASL_HOME_DIR=/data/pasl pasl start

# Add keys later
echo 'OPENAI_API_KEY="sk-..."' >> ~/.personal-ai/.env
```

`~/.personal-ai/config/config.json`:

```json
{ "log_level": "DEBUG", "port": 1567 }
```

Note: `pasl status`, `pasl ui` and the startup message use port 1567 regardless of `PASL_PORT`.

## 7. Using PASL from Python

```python
import asyncio
from pathlib import Path
from pasl.memory.manager import MemoryManager
from pasl.memory.model import Memory
from pasl.memory.retriever import MemoryRetriever

home = Path.home() / ".personal-ai"
mm = MemoryManager(
    sqlite_path=home / "memory" / "personal.db",
    lancedb_path=home / "embeddings" / "index",
    embedding_fn=lambda text: [0.0] * 128,   # replace with a real embedder
)

mm.store_memory(Memory(type="preference", content="Prefers dark mode", source="script"))
for m in MemoryRetriever(mm).retrieve("theme", limit=3):
    print(m.content)
```

Full request pipeline (context, routing, cache, events):

```python
from pasl.context.compiler import ContextCompiler
from pasl.controller.main import PASLController
from pasl.events.bus import EventBus
from pasl.llm.interface import LLMProvider
from pasl.llm.registry import register_all_providers
from pasl.memory.extractor import MemoryExtractor

register_all_providers()
controller = PASLController(
    context_compiler=ContextCompiler(MemoryRetriever(mm)),
    memory_manager=mm,
    memory_extractor=MemoryExtractor(),
    event_bus=EventBus(),
)
reply = asyncio.run(controller.handle_request(
    user_id="me", session_id="s1", query="I prefer short answers",
    provider=LLMProvider.FAKE, model="fake",
))
print(reply.content)
```

Pass a `ResponseCache(db_path)` as `cache=` to enable caching, and an `LLMRouter` as `router=` to customise routing. With no `provider`, the router chooses Ollama, or OpenAI for queries over 500 characters, containing *analyze / complex / architect / detailed / deep dive*, or retrieving more than 10 memories.

To add a provider, implement `LLMService` (`process_request`, `get_capabilities`, `health_check`), add a value to `LLMProvider`, and register it in `llm/registry.py`.

## 8. Troubleshooting

| Symptom | Likely cause and fix |
|---|---|
| `pasl: command not found` | `~/.local/bin` is not on `PATH`; restart the terminal or `source ~/.bashrc`. |
| `pasl status` says STOPPED right after `start` | Check `~/.personal-ai/logs/runtime.log` for a startup error (port in use, bad config). |
| `Failed to load config file` | `config.json` is invalid JSON; fix or delete it. |
| `⚠️ Ollama: Not detected` | Start Ollama (`ollama serve`); required only for local models. |
| `LLM Error` on `llm chat` | Model not pulled, or a cloud provider selected (see limitations). |
| `Failed to stop PASL` | Process already exited; remove `~/.personal-ai/pasl.pid`. |
| Memory search returns unrelated items | Expected with placeholder embeddings (see README → Known limitations). |

## 9. Running the tests

```bash
pip install -e ".[test]"
pytest
```

Tests use temporary directories and never touch `~/.personal-ai/`.
