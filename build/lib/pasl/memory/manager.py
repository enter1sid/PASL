from typing import List, Dict, Any, Optional
from pathlib import Path
from pasl.memory.model import Memory
from pasl.storage.sqlite.manager import SQLiteStorage
from pasl.storage.lancedb.manager import LanceDBStorage

class MemoryManager:
    """Orchestrates the storage and retrieval of memories across canonical and semantic layers"""
    def __init__(
        self, 
        sqlite_path: Path, 
        lancedb_path: Path, 
        embedding_fn
    ):
        self.sqlite = SQLiteStorage(sqlite_path)
        self.lancedb = LanceDBStorage("memories", lancedb_path, embedding_fn)

    def store_memory(self, memory: Memory) -> str:
        """Stores a memory in both canonical and semantic storage"""
        # 1. Store in SQLite (Canonical)
        self.sqlite.store_memory(memory.to_dict())
        
        # 2. Store in LanceDB (Semantic)
        self.lancedb.upsert_vector(
            memory.id, 
            memory.content, 
            memory.metadata
        )
        return memory.id

    def get_memory(self, memory_id: str) -> Optional[Memory]:
        """Retrieves a memory by ID from canonical storage"""
        data = self.sqlite.get_memory(memory_id)
        if data:
            return Memory(**data)
        return None

    def delete_memory(self, memory_id: str):
        """Deletes a memory from all storage layers"""
        self.sqlite.delete_memory(memory_id)
        self.lancedb.delete(memory_id)

    def list_all(self, memory_type: Optional[str] = None) -> List[Memory]:
        """Lists all memories from canonical storage"""
        data = self.sqlite.list_memories(memory_type)
        return [Memory(**item) for item in data]
