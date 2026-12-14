import pytest
from pathlib import Path
from pasl.context.model import ContextRequest, CompiledContext
from pasl.context.compiler import ContextCompiler
from pasl.memory.manager import MemoryManager
from pasl.memory.retriever import MemoryRetriever
from pasl.memory.model import Memory

def mock_embedding_fn(text: str) -> list[float]:
    vec = [0.0] * 128
    if "python" in text.lower():
        vec[0] = 1.0
    if "cooking" in text.lower():
        vec[1] = 1.0
    return vec

@pytest.fixture
def context_system(tmp_path):
    sqlite_path = tmp_path / "pasl.db"
    lancedb_path = tmp_path / "lancedb"
    lancedb_path.mkdir()
    
    manager = MemoryManager(sqlite_path, lancedb_path, mock_embedding_fn)
    retriever = MemoryRetriever(manager)
    compiler = ContextCompiler(retriever)
    
    return compiler, manager

def test_compile_relevant_knowledge(context_system):
    compiler, manager = context_system
    
    # Store a preference and a fact
    manager.store_memory(Memory(type="preference", content="I prefer Python", domain="coding"))
    manager.store_memory(Memory(type="fact", content="Python is a language", domain="coding"))
    manager.store_memory(Memory(type="fact", content="The sky is blue", domain="nature"))
    
    request = ContextRequest(
        query="Tell me about Python",
        session_id="sess-1",
        user_id="user-1",
        max_memories=5,
        max_distance=0.1 # Very strict distance to filter out "sky is blue"
    )
    
    context = compiler.compile(request)
    
    # Verify preferences are separated
    assert len(context.preferences) == 1
    assert context.preferences[0].content == "I prefer Python"
    
    # Verify relevant memories are included
    assert len(context.relevant_memories) == 1
    assert context.relevant_memories[0].content == "Python is a language"
    
    # Verify irrelevant knowledge is excluded
    for mem in context.relevant_memories:
        assert "sky is blue" not in mem.content

def test_compile_importance_filter(context_system):
    compiler, manager = context_system
    
    manager.store_memory(Memory(type="fact", content="Important fact", importance=0.9))
    manager.store_memory(Memory(type="fact", content="Trivial fact", importance=0.1))
    
    request = ContextRequest(
        query="General search",
        session_id="sess-1",
        user_id="user-1",
        min_importance=0.5
    )
    
    context = compiler.compile(request)
    
    all_mems = context.preferences + context.relevant_memories
    assert len(all_mems) == 1
    assert all_mems[0].content == "Important fact"

def test_compile_domain_filter(context_system):
    compiler, manager = context_system
    
    manager.store_memory(Memory(type="fact", content="Python fact", domain="coding"))
    manager.store_memory(Memory(type="fact", content="Cooking fact", domain="culinary"))
    
    request = ContextRequest(
        query="General search",
        session_id="sess-1",
        user_id="user-1",
        domain_filter="coding"
    )
    
    context = compiler.compile(request)
    
    all_mems = context.preferences + context.relevant_memories
    assert len(all_mems) == 1
    assert all_mems[0].domain == "coding"

def test_compile_max_memories(context_system):
    compiler, manager = context_system
    
    for i in range(20):
        manager.store_memory(Memory(type="fact", content=f"Fact {i}", domain="general"))
    
    request = ContextRequest(
        query="General search",
        session_id="sess-1",
        user_id="user-1",
        max_memories=5
    )
    
    context = compiler.compile(request)
    
    total = len(context.preferences) + len(context.relevant_memories)
    assert total <= 5
