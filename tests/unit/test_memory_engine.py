import pytest
from pathlib import Path
from pasl.memory.model import Memory
from pasl.memory.manager import MemoryManager
from pasl.memory.retriever import MemoryRetriever
from pasl.memory.extractor import MemoryExtractor

def mock_embedding_fn(text: str) -> list[float]:
    # Simple mock embedding: vector based on presence of keywords
    vec = [0.0] * 128
    if "python" in text.lower():
        vec[0] = 1.0
    if "cooking" in text.lower():
        vec[1] = 1.0
    if "complexity" in text.lower():
        vec[2] = 1.0
    return vec

@pytest.fixture
def memory_system(tmp_path):
    sqlite_path = tmp_path / "pasl.db"
    lancedb_path = tmp_path / "lancedb"
    lancedb_path.mkdir()
    
    manager = MemoryManager(sqlite_path, lancedb_path, mock_embedding_fn)
    retriever = MemoryRetriever(manager)
    extractor = MemoryExtractor()
    
    return manager, retriever, extractor

def test_memory_lifecycle(memory_system):
    manager, retriever, extractor = memory_system
    
    # 1. Input text
    text = "I prefer Python solutions with good time and space complexity"
    
    # 2. Extraction
    candidates = extractor.extract(text)
    assert len(candidates) == 1
    assert candidates[0].type == "preference"
    
    # 3. Storage
    mem = candidates[0]
    mem_id = manager.store_memory(mem)
    assert mem_id is not None
    
    # 4. Retrieval (Related)
    results = retriever.retrieve("Tell me about Python")
    assert len(results) == 1
    assert results[0].id == mem_id
    assert "Python" in results[0].content
    
    # 5. Retrieval (Unrelated)
    results_unrelated = retriever.retrieve("How do I cook pasta?", max_distance=1.0)
    assert len(results_unrelated) == 0

def test_memory_filtering(memory_system):
    manager, retriever, extractor = memory_system
    
    # Store a low-importance memory
    manager.store_memory(Memory(
        type="fact", 
        content="The sky is blue", 
        importance=0.1, 
        confidence=1.0
    ))
    
    # Store a high-importance memory
    manager.store_memory(Memory(
        type="preference", 
        content="I prefer Python", 
        importance=0.9, 
        confidence=1.0
    ))
    
    # Retrieve with importance filter
    results = retriever.retrieve("General search", min_importance=0.5)
    assert len(results) == 1
    assert "Python" in results[0].content

def test_memory_duplicate_handling(memory_system):
    manager, retriever, extractor = memory_system
    
    mem = Memory(id="fixed-id", type="pref", content="I like tea")
    manager.store_memory(mem)
    
    # Update the same memory ID
    mem_updated = Memory(id="fixed-id", type="pref", content="I love tea")
    manager.store_memory(mem_updated)
    
    # Verify only one exists and it's updated
    all_mems = manager.list_all()
    assert len(all_mems) == 1
    assert all_mems[0].content == "I love tea"
