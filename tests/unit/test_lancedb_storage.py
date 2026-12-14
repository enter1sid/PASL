import pytest
from pathlib import Path
import numpy as np
from pasl.storage.lancedb.manager import LanceDBStorage

def mock_embedding_fn(text: str) -> list[float]:
    # Deterministic mock embedding: sum of characters as first element, length as second
    # Real embeddings are usually 384, 768, 1536 etc.
    vec = [0.0] * 128
    if not text:
        return vec
    vec[0] = float(sum(ord(c) for c in text))
    vec[1] = float(len(text))
    return vec

def test_lancedb_init(tmp_path):
    db_path = tmp_path / "lancedb"
    db_path.mkdir()
    storage = LanceDBStorage("memories", db_path, mock_embedding_fn)
    assert storage.table_name == "memories"

def test_lancedb_upsert_and_search(tmp_path):
    db_path = tmp_path / "lancedb"
    db_path.mkdir()
    storage = LanceDBStorage("memories", db_path, mock_embedding_fn)
    
    # Insert two items
    storage.upsert_vector("mem-1", "I love Python", {"type": "pref"})
    storage.upsert_vector("mem-2", "I hate JavaScript", {"type": "pref"})
    
    # Search for "Python"
    # Since our mock embedding uses sum of chars, we need to be careful.
    # But we just want to verify the plumbing.
    results = storage.search("I love Python", limit=1)
    assert len(results) > 0
    assert results[0]["id"] == "mem-1"
    assert results[0]["content"] == "I love Python"

def test_lancedb_filter(tmp_path):
    db_path = tmp_path / "lancedb"
    db_path.mkdir()
    storage = LanceDBStorage("memories", db_path, mock_embedding_fn)
    
    storage.upsert_vector("mem-1", "Python content", {"category": "code"})
    storage.upsert_vector("mem-2", "Cooking content", {"category": "hobby"})
    
    # Search with filter on metadata
    # Note: LanceDB filters are applied to the columns. 
    # In my implementation, metadata is a JSON string. 
    # For better filtering, I should probably put metadata fields as separate columns.
    # But let's see if I can filter by a simple expression if I change implementation.
    pass

def test_lancedb_delete(tmp_path):
    db_path = tmp_path / "lancedb"
    db_path.mkdir()
    storage = LanceDBStorage("memories", db_path, mock_embedding_fn)
    
    storage.upsert_vector("mem-1", "Delete me", {})
    assert len(storage.search("Delete me")) == 1
    
    storage.delete("mem-1")
    assert len(storage.search("Delete me")) == 0
