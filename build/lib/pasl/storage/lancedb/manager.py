import lancedb
import pyarrow as pa
from pathlib import Path
from typing import List, Dict, Any, Optional, Callable
import numpy as np

class LanceDBStorage:
    """Semantic retrieval index for PASL"""
    def __init__(self, table_name: str, db_path: Path, embedding_fn: Callable[[str], List[float]]):
        self.db_path = db_path
        self.table_name = table_name
        self.embedding_fn = embedding_fn
        
        self.db = lancedb.connect(str(db_path))
        self.table = self._initialize_table()

    def _initialize_table(self):
        """Create the table if it doesn't exist"""
        if self.table_name in self.db.table_names():
            return self.db.open_table(self.table_name)
        
        # Determine dimension from the embedding function
        dummy_vector = self.embedding_fn("init")
        
        # Create table with an initial record to define schema
        data = [{
            "id": "init",
            "vector": dummy_vector,
            "content": "init",
            "metadata": "{}"
        }]
        
        table = self.db.create_table(self.table_name, data=data)
        # Remove the init record
        table.delete("id = 'init'")
        return table

    def upsert_vector(self, memory_id: str, content: str, metadata: Dict[str, Any]):
        """Insert or update a vector in the index"""
        vector = self.embedding_fn(content)
        import json
        
        data = [{
            "id": memory_id,
            "vector": vector,
            "content": content,
            "metadata": json.dumps(metadata)
        }]
        
        # LanceDB doesn't have a simple "upsert" for ID by default in all versions, 
        # so we delete and re-insert for this implementation.
        self.table.delete(f"id = '{memory_id}'")
        self.table.add(data)

    def search(self, query: str, limit: int = 5, filter_expr: Optional[str] = None) -> List[Dict[str, Any]]:
        """Semantic search for memories"""
        query_vector = self.embedding_fn(query)
        
        # LanceDB search
        search_query = self.table.search(query_vector)
        
        if filter_expr:
            search_query = search_query.where(filter_expr)
            
        results = search_query.limit(limit).to_list()
        
        import json
        output = []
        for res in results:
            output.append({
                "id": res["id"],
                "content": res["content"],
                "score": res["_distance"],
                "metadata": json.loads(res["metadata"]) if res["metadata"] else {}
            })
        return output

    def delete(self, memory_id: str):
        """Remove a vector from the index"""
        self.table.delete(f"id = '{memory_id}'")
