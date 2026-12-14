from typing import List, Dict, Any, Optional
from pasl.memory.model import Memory
from pasl.memory.manager import MemoryManager

class MemoryRetriever:
    """Handles the retrieval and ranking of relevant memories"""
    def __init__(self, manager: MemoryManager):
        self.manager = manager

    def retrieve(
        self, 
        query: str, 
        limit: int = 5, 
        min_confidence: float = 0.0,
        min_importance: float = 0.0,
        domain_filter: Optional[str] = None,
        max_distance: float = 10.0
    ) -> List[Memory]:
        """
        Retrieves relevant memories based on semantic similarity, 
        then filters and ranks them.
        """
        # 1. Semantic search from LanceDB
        semantic_results = self.manager.lancedb.search(query, limit=limit * 2)
        
        # 2. Hydrate from SQLite and Filter/Rank
        relevant_memories = []
        for res in semantic_results:
            # Distance filter: if the result is too far, ignore it
            if res["score"] > max_distance:
                continue
                
            mem_id = res["id"]
            mem = self.manager.get_memory(mem_id)
            
            if not mem:
                continue
            
            # Apply hard filters
            if mem.confidence < min_confidence:
                continue
            if mem.importance < min_importance:
                continue
            if domain_filter and mem.domain != domain_filter:
                continue
                
            # Calculate a final score: (1 / (1 + distance)) * (confidence * importance)
            score = (1.0 / (1.0 + res["score"])) * mem.confidence * mem.importance
            
            relevant_memories.append(mem)

        # Sort by confidence * importance (simple ranking for now)
        relevant_memories.sort(key=lambda x: x.confidence * x.importance, reverse=True)
        
        return relevant_memories[:limit]
