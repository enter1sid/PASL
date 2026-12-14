import pytest
from pathlib import Path
from pasl.storage.sqlite.manager import SQLiteStorage
from pasl.storage.lancedb.manager import LanceDBStorage

def mock_embedding_fn(text: str) -> list[float]:
    vec = [0.0] * 128
    if not text:
        return vec
    vec[0] = float(sum(ord(c) for c in text))
    vec[1] = float(len(text))
    return vec

def test_rebuild_semantic_index(tmp_path):
    # 1. Setup
    sqlite_path = tmp_path / "pasl.db"
    lancedb_path = tmp_path / "lancedb"
    lancedb_path.mkdir()
    
    sqlite_storage = SQLiteStorage(sqlite_path)
    lancedb_storage = LanceDBStorage("memories", lancedb_path, mock_embedding_fn)
    
    # 2. Store some data in SQLite
    memories = [
        {"id": "1", "type": "pref", "content": "I like Python", "metadata": {}},
        {"id": "2", "type": "fact", "content": "The sky is blue", "metadata": {}},
        {"id": "3", "type": "pref", "content": "I use Linux", "metadata": {}},
    ]
    for m in memories:
        sqlite_storage.store_memory(m)
    
    # 3. Pre-populate LanceDB and then clear it to simulate loss
    for m in memories:
        lancedb_storage.upsert_vector(m["id"], m["content"], m["metadata"])
    
    # Simulate index loss by deleting the LanceDB directory
    import shutil
    shutil.rmtree(lancedb_path)
    lancedb_path.mkdir()
    
    # Re-initialize LanceDB storage
    lancedb_storage = LanceDBStorage("memories", lancedb_path, mock_embedding_fn)
    
    # Verify index is empty
    assert len(lancedb_storage.search("Python")) == 0
    
    # 4. Rebuild from SQLite
    canonical_data = sqlite_storage.list_memories()
    for row in canonical_data:
        lancedb_storage.upsert_vector(
            row["id"], 
            row["content"], 
            row["metadata"]
        )
    
    # 5. Verify retrieval works again
    results = lancedb_storage.search("I like Python", limit=1)
    assert len(results) > 0
    assert results[0]["id"] == "1"
    assert results[0]["content"] == "I like Python"
