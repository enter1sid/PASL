import pytest
from pathlib import Path
from pasl.memory.manager import MemoryManager
from pasl.context.compiler import ContextCompiler
from pasl.core.runtime.state import StateManager
from pasl.mcp.tools import MCPToolHandlers
from pasl.mcp.resources import MCPResourceHandlers
from pasl.mcp.server import MCPServer
from pasl.memory.model import Memory

def mock_embedding_fn(text: str) -> list[float]:
    vec = [0.0] * 128
    if "python" in text.lower():
        vec[0] = 1.0
    return vec

@pytest.fixture
def mcp_system(tmp_path):
    sqlite_path = tmp_path / "pasl.db"
    lancedb_path = tmp_path / "lancedb"
    lancedb_path.mkdir()
    
    mem_manager = MemoryManager(sqlite_path, lancedb_path, mock_embedding_fn)
    from pasl.memory.retriever import MemoryRetriever
    retriever = MemoryRetriever(mem_manager)
    compiler = ContextCompiler(retriever)
    state_manager = StateManager()
    
    tool_handlers = MCPToolHandlers(mem_manager, compiler)
    res_handlers = MCPResourceHandlers(mem_manager, state_manager)
    server = MCPServer(tool_handlers, res_handlers)
    
    return server, mem_manager, state_manager

def test_mcp_tool_store_and_get(mcp_system):
    server, mem_manager, _ = mcp_system
    
    # Store memory via tool
    res = server.call_tool("store_memory", {"content": "I love Rust", "memory_type": "preference"})
    assert res["status"] == "success"
    mem_id = res["result"]
    
    # Get memory via tool
    res_get = server.call_tool("get_memory", {"memory_id": mem_id})
    assert res_get["status"] == "success"
    assert res_get["result"]["content"] == "I love Rust"

def test_mcp_tool_search(mcp_system):
    server, mem_manager, _ = mcp_system
    
    # Store something semantic
    mem_manager.store_memory(Memory(type="fact", content="Python is great", domain="coding"))
    
    res = server.call_tool("search_memory", {"query": "programming in python"})
    assert res["status"] == "success"
    assert len(res["result"]) > 0
    assert "Python" in res["result"][0]["content"]

def test_mcp_tool_context(mcp_system):
    server, mem_manager, _ = mcp_system
    
    # Store a preference
    mem_manager.store_memory(Memory(type="preference", content="I prefer dark mode", domain="ui"))
    
    res = server.call_tool("get_user_context", {
        "user_id": "user-1", 
        "session_id": "sess-1", 
        "query": "What are my settings?"
    })
    
    assert res["status"] == "success"
    assert "dark mode" in res["result"]["preferences"][0]

def test_mcp_resource_status(mcp_system):
    server, _, state_manager = mcp_system
    
    state_manager.state = state_manager.state.STARTING # manually set for test
    
    res = server.read_resource("runtime://status")
    assert res["status"] == "success"
    assert res["result"]["state"] == "STARTING"

def test_mcp_resource_preferences(mcp_system):
    server, mem_manager, _ = mcp_system
    
    mem_manager.store_memory(Memory(type="preference", content="Prefer Vim"))
    
    res = server.read_resource("user://preferences")
    assert res["status"] == "success"
    assert "Prefer Vim" in res["result"]["preferences"]

def test_mcp_invalid_tool(mcp_system):
    server, _, _ = mcp_system
    res = server.call_tool("non_existent_tool", {})
    assert res["status"] == "error"
    assert "not found" in res["error"]

def test_mcp_invalid_resource(mcp_system):
    server, _, _ = mcp_system
    res = server.read_resource("invalid://uri")
    assert res["status"] == "error"
    assert "not found" in res["error"]
