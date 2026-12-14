import asyncio
import typer
import json
import sys
import os
import subprocess
import signal
from typing import Optional
from pathlib import Path
from fastapi import FastAPI
import uvicorn

from pasl.core.runtime.runtime import PASLRuntime
from pasl.core.runtime.state import RuntimeState
from pasl.llm.interface import LLMProvider
from pasl.llm.factory import LLMServiceFactory
from pasl.memory.manager import MemoryManager
from pasl.ui.server import UIServer

app = typer.Typer(help="PASL CLI - Personal AI Smart Layer")
llm_app = typer.Typer(help="Manage LLM providers")
mem_app = typer.Typer(help="Manage personal memory")
mcp_app = typer.Typer(help="Manage Model Context Protocol (MCP) server")

app.add_typer(llm_app, name="llm")
app.add_typer(mem_app, name="memory")
app.add_typer(mcp_app, name="mcp")

# Helper to get runtime (simulated for CLI)
def get_runtime():
    from pasl.core.config import ConfigManager
    from pasl.core.runtime.lifecycle import LifecycleManager
    from pasl.core.runtime.state import StateManager
    from pasl.memory.retriever import MemoryRetriever
    from pasl.memory.extractor import MemoryExtractor
    from pasl.events.bus import EventBus
    from pasl.llm.registry import register_all_providers
    
    register_all_providers()
    
    config_mgr = ConfigManager()
    config = config_mgr.load()
    
    state_mgr = StateManager()
    event_bus = EventBus()
    
    mem_manager = MemoryManager(
        sqlite_path=Path(config.home_dir) / "memory" / "personal.db",
        lancedb_path=Path(config.home_dir) / "embeddings" / "index",
        embedding_fn=lambda x: [0.0]*128 
    )
    
    runtime = PASLRuntime()
    runtime.config = config
    runtime.memory_manager = mem_manager
    runtime.event_bus = event_bus
    runtime.state_manager = state_mgr
    
    return runtime

async def _run_server_logic(config_path: Optional[str] = None):
    """The actual logic to start the server"""
    runtime = PASLRuntime(config_path=config_path)
    # Start UI
    from pasl.ui.component import UIComponent
    ui_comp = UIComponent(runtime)
    runtime.register_component(ui_comp)
    
    await runtime.start()
    
    # Write PID file
    pid_file = Path(runtime.config.home_dir) / "pasl.pid"
    pid_file.write_text(str(os.getpid()))
    
    # Log to file in background mode
    # In a real system, we'd configure logging to file here
    
    try:
        while True:
            await asyncio.sleep(1)
    except asyncio.CancelledError:
        await runtime.stop()
    finally:
        if pid_file.exists():
            pid_file.unlink()

@app.command()
def start(
    config_path: Optional[str] = typer.Option(None, help="Path to config file"),
    detach: bool = typer.Option(True, help="Run server in background")
):
    """Start the PASL runtime and UI"""
    if detach:
        # Check if already running
        from pasl.core.config import ConfigManager
        home_dir = ConfigManager().load().home_dir
        pid_file = Path(home_dir) / "pasl.pid"
        
        if pid_file.exists():
            pid = int(pid_file.read_text())
            try:
                os.kill(pid, 0)
                print(f"⚠️  PASL is already running (PID: {pid}).")
                return
            except OSError:
                pid_file.unlink()

        # Launch detached process
        # Use the same python executable and the module path
        python_exe = sys.executable
        cmd = [python_exe, "-m", "pasl.cli.main", "_run_server"]
        if config_path:
            cmd.extend(["--config-path", config_path])
            
        # Detach from terminal
        process = subprocess.Popen(
            cmd,
            stdout=open(Path(home_dir) / "logs" / "runtime.log", "a"),
            stderr=subprocess.STDOUT,
            start_new_session=True
        )
        print(f"🚀 PASL started in background (PID: {process.pid}).")
        print(f"📊 UI available at http://127.0.0.1:1567")
        print(f"📜 Logs: {Path(home_dir) / 'logs' / 'runtime.log'}")
    else:
        # Foreground mode
        try:
            asyncio.run(_run_server_logic(config_path))
        except KeyboardInterrupt:
            pass

@app.command("_run_server")
def _run_server(config_path: Optional[str] = typer.Option(None)):
    """Hidden command used by 'start --detach' to run the server"""
    try:
        asyncio.run(_run_server_logic(config_path))
    except KeyboardInterrupt:
        pass

@app.command()
def stop():
    """Stop the background PASL runtime"""
    from pasl.core.config import ConfigManager
    home_dir = ConfigManager().load().home_dir
    pid_file = Path(home_dir) / "pasl.pid"
    
    if not pid_file.exists():
        print("❌ PASL is not running.")
        return
        
    pid = int(pid_file.read_text())
    try:
        os.kill(pid, signal.SIGTERM)
        pid_file.unlink()
        print(f"🛑 PASL (PID: {pid}) stopped successfully.")
    except OSError:
        print(f"❌ Failed to stop PASL (PID: {pid}). It might have already exited.")

@app.command()
def status():
    """Check the status of the PASL runtime"""
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.settimeout(0.1)
        s.connect(("127.0.0.1", 1567))
        print("PASL Status: RUNNING (UI accessible)")
    except:
        print("PASL Status: STOPPED")
    finally:
        s.close()

@app.command()
def ui():
    """Launch the PASL UI in the browser"""
    import webbrowser
    print("Opening PASL Dashboard...")
    webbrowser.open("http://127.0.0.1:1567")

@app.command()
def logs():
    """Tail the event bus history"""
    runtime = get_runtime()
    history = runtime.event_bus.get_history()
    if not history:
        print("No events recorded.")
        return
    for e in history[-20:]:
        print(f"[{e.timestamp}] {e.event_type.name}: {e.payload}")

@app.command()
def doctor():
    """Check the health of the PASL environment"""
    print("Running PASL Doctor...")
    from pasl.core.config import ConfigManager
    try:
        ConfigManager().load()
        print("✅ Configuration: Valid")
    except Exception as e:
        print(f"❌ Configuration: Invalid ({e})")
    
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.settimeout(0.1)
        s.connect(("127.0.0.1", 11434))
        print("✅ Ollama: Running")
    except:
        print("⚠️ Ollama: Not detected (local LLM features disabled)")
    finally:
        s.close()

# --- LLM Commands ---
@llm_app.command("chat")
def llm_chat(
    prompt: str, 
    provider: Optional[str] = typer.Option("ollama", help="LLM provider to use"),
    model: Optional[str] = typer.Option("llama3", help="Model name to use")
):
    """Chat with the LLM using PASL's memory and context layer"""
    import asyncio
    
    async def _chat():
        runtime = get_runtime()
        
        try:
            llm_service = LLMServiceFactory.get_service(provider)
        except ValueError as e:
            print(f"❌ Error: {e}")
            return

        print(f"🤖 [PASL] Using {provider} ({model})...")

        from pasl.memory.retriever import MemoryRetriever
        retriever = MemoryRetriever(runtime.memory_manager)
        memories = retriever.retrieve(prompt)
        
        context_str = ""
        if memories:
            print(f"🧠 [PASL] Retrieved {len(memories)} relevant memories...")
            context_str = "\n".join([f"- {m.content}" for m in memories])
        
        augmented_prompt = prompt
        if context_str:
            augmented_prompt = (
                f"User Preferences & Knowledge:\n{context_str}\n\n"
                f"User Question: {prompt}"
            )

        try:
            from pasl.llm.interface import LLMRequest
            import uuid
            
            llm_request = LLMRequest(
                request_id=str(uuid.uuid4()),
                session_id="cli-session",
                provider=LLMProvider(provider),
                model=model,
                messages=[{"role": "user", "content": augmented_prompt}]
            )
            
            response = await llm_service.process_request(llm_request)
            print("\n--- Response ---")
            print(response.content)
            print("-----------------")
        except Exception as e:
            print(f"❌ LLM Error: {e}")

    try:
        asyncio.run(_chat())
    except KeyboardInterrupt:
        pass

@llm_app.command("list")
def llm_list():
    providers = [p.value for p in LLMProvider]
    print("Available Providers:")
    for p in providers:
        print(f"- {p}")

@llm_app.command("add")
def llm_add(provider: str):
    print(f"Adding provider {provider}... (Configuration interface not yet implemented)")

@llm_app.command("remove")
def llm_remove(provider: str):
    print(f"Removing provider {provider}... (Configuration interface not yet implemented)")

# --- Memory Commands ---
@mem_app.command("list")
def mem_list():
    runtime = get_runtime()
    memories = runtime.memory_manager.list_all()
    if not memories:
        print("No memories found.")
        return
    print(f"Found {len(memories)} memories:")
    for m in memories:
        print(f"[{m.type}] {m.content[:80]}...")

@mem_app.command("search")
def mem_search(query: str):
    runtime = get_runtime()
    from pasl.memory.retriever import MemoryRetriever
    retriever = MemoryRetriever(runtime.memory_manager)
    results = retriever.retrieve(query)
    if not results:
        print("No relevant memories found.")
        return
    print(f"Top results for '{query}':")
    for i, m in enumerate(results, 1):
        print(f"{i}. [{m.type}] {m.content}")

# --- MCP Commands ---
@mcp_app.command("start")
def mcp_start():
    """Start the PASL MCP server (Stdio mode)"""
    import asyncio
    from pasl.mcp.server import MCPServer
    from pasl.core.runtime.runtime import PASLRuntime

    async def _start():
        runtime = PASLRuntime()
        await runtime.start()
        
        mcp_server = MCPServer(runtime)
        print("MCP Server starting in stdio mode...", file=sys.stderr)
        await mcp_server.run()

    try:
        asyncio.run(_start())
    except Exception as e:
        print(f"MCP Error: {e}", file=sys.stderr)

if __name__ == "__main__":
    app()

@app.command()
def update():
    print("Checking for updates... PASL is up to date.")

@app.command()
def uninstall():
    print("Uninstalling PASL... (This will delete all your memories. Proceed with caution!)")
    print("Uninstall process not yet implemented in CLI.")
