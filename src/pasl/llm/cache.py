import hashlib
import json
import sqlite3
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Tuple
from pathlib import Path
from pasl.llm.interface import LLMResponse

class ResponseCache:
    """Caches LLM responses to avoid redundant API calls and reduce latency"""
    def __init__(self, db_path: Path, ttl_hours: int = 24):
        self.db_path = db_path
        self.ttl = timedelta(hours=ttl_hours)
        self._initialize_db()

    def _initialize_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS llm_cache (
                    cache_key TEXT PRIMARY KEY,
                    response_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    provider TEXT,
                    model TEXT
                )
            """)
            conn.commit()

    def generate_key(self, query: str, context_hash: str, provider: str, model: str) -> str:
        """Creates a unique key based on input and context"""
        raw_key = f"{provider}:{model}:{query}:{context_hash}"
        return hashlib.sha256(raw_key.encode()).hexdigest()

    def get(self, key: str) -> Optional[LLMResponse]:
        """Retrieve a response from cache if it hasn't expired"""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            row = conn.execute("SELECT * FROM llm_cache WHERE cache_key = ?", (key,)).fetchone()
            
            if row:
                # Check TTL
                created_at = datetime.fromisoformat(row["created_at"])
                if datetime.utcnow() - created_at > self.ttl:
                    # Expired
                    conn.execute("DELETE FROM llm_cache WHERE cache_key = ?", (key,))
                    conn.commit()
                    return None
                
                data = json.loads(row["response_json"])
                return LLMResponse(**data)
        return None

    def set(self, key: str, response: LLMResponse):
        """Store a response in the cache"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO llm_cache (cache_key, response_json, created_at, provider, model) VALUES (?, ?, ?, ?, ?)",
                (key, response.model_dump_json(), datetime.utcnow().isoformat(), response.provider, response.model)
            )
            conn.commit()

    def clear(self):
        """Clear all cached responses"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM llm_cache")
            conn.commit()
