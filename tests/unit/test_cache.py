import pytest
import json
import sqlite3
import datetime
from pathlib import Path
from pasl.llm.cache import ResponseCache
from pasl.llm.interface import LLMResponse, LLMProvider

def test_cache_set_get(tmp_path):
    db_path = tmp_path / "cache.db"
    cache = ResponseCache(db_path)
    
    key = "test-key"
    response = LLMResponse(
        request_id="req-1",
        provider=LLMProvider.OLLAMA,
        model="llama3",
        content="Cached Response"
    )
    
    cache.set(key, response)
    retrieved = cache.get(key)
    
    assert retrieved is not None
    assert retrieved.content == "Cached Response"
    assert retrieved.model == "llama3"

def test_cache_miss(tmp_path):
    db_path = tmp_path / "cache.db"
    cache = ResponseCache(db_path)
    
    assert cache.get("non-existent") is None

def test_cache_ttl(tmp_path):
    db_path = tmp_path / "cache.db"
    cache = ResponseCache(db_path, ttl_hours=0)
    
    key = "test-key"
    response = LLMResponse(
        request_id="req-1",
        provider=LLMProvider.OLLAMA,
        model="llama3",
        content="Expired Response"
    )
    
    cache.set(key, response)
    
    # Manually set the date back in the DB to force expiration
    with sqlite3.connect(db_path) as conn:
        past_date = (datetime.datetime.utcnow() - datetime.timedelta(days=1)).isoformat()
        conn.execute("UPDATE llm_cache SET created_at = ? WHERE cache_key = ?", (past_date, key))
        conn.commit()
    
    assert cache.get(key) is None

def test_cache_clear(tmp_path):
    db_path = tmp_path / "cache.db"
    cache = ResponseCache(db_path)
    
    cache.set("k1", LLMResponse(request_id="1", provider=LLMProvider.OLLAMA, model="m1", content="c1"))
    cache.set("k2", LLMResponse(request_id="2", provider=LLMProvider.OLLAMA, model="m1", content="c2"))
    
    cache.clear()
    assert cache.get("k1") is None
    assert cache.get("k2") is None
