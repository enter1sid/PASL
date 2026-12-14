import sqlite3
import json
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional

class SQLiteStorage:
    """Canonical structured source of truth for PASL"""
    def __init__(self, db_path: Path):
        self.db_path = db_path
        self._initialize_db()

    def _get_connection(self):
        # Return a connection with row factory for dict-like access
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _initialize_db(self):
        """Create initial tables"""
        with self._get_connection() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    id TEXT PRIMARY KEY,
                    type TEXT NOT NULL,
                    domain TEXT,
                    subject TEXT,
                    content TEXT NOT NULL,
                    confidence REAL DEFAULT 1.0,
                    importance REAL DEFAULT 0.5,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    source TEXT,
                    metadata TEXT
                )
            """)
            conn.commit()

    def store_memory(self, memory: Dict[str, Any]) -> str:
        """Store or update a memory record"""
        # Handle metadata as JSON
        metadata = json.dumps(memory.get("metadata", {}))
        
        now = datetime.utcnow().isoformat()
        
        query = """
            INSERT INTO memories (id, type, domain, subject, content, confidence, importance, created_at, updated_at, source, metadata)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(id) DO UPDATE SET
                type=excluded.type,
                domain=excluded.domain,
                subject=excluded.subject,
                content=excluded.content,
                confidence=excluded.confidence,
                importance=excluded.importance,
                updated_at=?,
                source=excluded.source,
                metadata=excluded.metadata
        """
        
        with self._get_connection() as conn:
            conn.execute(query, (
                memory["id"],
                memory["type"],
                memory.get("domain"),
                memory.get("subject"),
                memory["content"],
                memory.get("confidence", 1.0),
                memory.get("importance", 0.5),
                now, # created_at (used if insert)
                now, # updated_at (used if insert)
                memory.get("source"),
                metadata,
                now  # updated_at (used if update)
            ))
            conn.commit()
        return memory["id"]

    def get_memory(self, memory_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a single memory by ID"""
        with self._get_connection() as conn:
            row = conn.execute("SELECT * FROM memories WHERE id = ?", (memory_id,)).fetchone()
            if row:
                res = dict(row)
                res["metadata"] = json.loads(res["metadata"]) if res["metadata"] else {}
                return res
        return None

    def list_memories(self, memory_type: Optional[str] = None) -> List[Dict[str, Any]]:
        """List memories, optionally filtered by type"""
        with self._get_connection() as conn:
            if memory_type:
                rows = conn.execute("SELECT * FROM memories WHERE type = ?", (memory_type,)).fetchall()
            else:
                rows = conn.execute("SELECT * FROM memories").fetchall()
            
            results = []
            for row in rows:
                res = dict(row)
                res["metadata"] = json.loads(res["metadata"]) if res["metadata"] else {}
                results.append(res)
            return results

    def delete_memory(self, memory_id: str):
        """Delete a memory record"""
        with self._get_connection() as conn:
            conn.execute("DELETE FROM memories WHERE id = ?", (memory_id,))
            conn.commit()
