import pytest
from pathlib import Path
from pasl.storage.sqlite.manager import SQLiteStorage

def test_sqlite_init(tmp_path):
    db_path = tmp_path / "pasl.db"
    storage = SQLiteStorage(db_path)
    assert db_path.exists()

def test_store_and_get_memory(tmp_path):
    db_path = tmp_path / "pasl.db"
    storage = SQLiteStorage(db_path)
    
    mem_id = "mem-1"
    memory = {
        "id": mem_id,
        "type": "preference",
        "domain": "programming",
        "subject": "python",
        "content": "Prefer optimized solutions",
        "confidence": 0.9,
        "importance": 0.8,
        "source": "conversation",
        "metadata": {"user_id": "user-123"}
    }
    
    storage.store_memory(memory)
    retrieved = storage.get_memory(mem_id)
    
    assert retrieved is not None
    assert retrieved["id"] == mem_id
    assert retrieved["content"] == "Prefer optimized solutions"
    assert retrieved["metadata"]["user_id"] == "user-123"
    assert "created_at" in retrieved

def test_update_memory(tmp_path):
    db_path = tmp_path / "pasl.db"
    storage = SQLiteStorage(db_path)
    
    mem_id = "mem-1"
    memory = {
        "id": mem_id,
        "type": "preference",
        "content": "Old content"
    }
    storage.store_memory(memory)
    
    # Update content
    memory["content"] = "New content"
    storage.store_memory(memory)
    
    retrieved = storage.get_memory(mem_id)
    assert retrieved["content"] == "New content"

def test_list_memories(tmp_path):
    db_path = tmp_path / "pasl.db"
    storage = SQLiteStorage(db_path)
    
    storage.store_memory({"id": "1", "type": "pref", "content": "c1"})
    storage.store_memory({"id": "2", "type": "pref", "content": "c2"})
    storage.store_memory({"id": "3", "type": "fact", "content": "c3"})
    
    all_mems = storage.list_memories()
    assert len(all_mems) == 3
    
    pref_mems = storage.list_memories(memory_type="pref")
    assert len(pref_mems) == 2

def test_delete_memory(tmp_path):
    db_path = tmp_path / "pasl.db"
    storage = SQLiteStorage(db_path)
    
    mem_id = "mem-1"
    storage.store_memory({"id": mem_id, "type": "pref", "content": "c1"})
    assert storage.get_memory(mem_id) is not None
    
    storage.delete_memory(mem_id)
    assert storage.get_memory(mem_id) is None
