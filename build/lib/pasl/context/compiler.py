from typing import List, Dict, Any, Optional
from pasl.context.model import ContextRequest, CompiledContext
from pasl.memory.retriever import MemoryRetriever
from pasl.memory.model import Memory

class ContextCompiler:
    """Compiles retrieved knowledge into a provider-independent context"""
    def __init__(self, retriever: MemoryRetriever):
        self.retriever = retriever

    def compile(self, request: ContextRequest) -> CompiledContext:
        """
        Orchestrates the gathering of context.
        """
        # 1. Retrieve relevant memories
        all_relevant = self.retriever.retrieve(
            query=request.query,
            limit=request.max_memories,
            min_importance=request.min_importance,
            domain_filter=request.domain_filter,
            max_distance=request.max_distance
        )
        
        preferences = []
        other_memories = []
        
        for mem in all_relevant:
            if mem.type == "preference":
                preferences.append(mem)
            else:
                other_memories.append(mem)
        
        # 2. Handle User Profile (Mocked for now)
        user_profile = {}
        if request.include_profile:
            user_profile = {"user_id": request.user_id, "status": "active"}

        # 3. Constraints
        constraints = []
        if request.include_preferences:
            for pref in preferences:
                constraints.append(f"User preference: {pref.content}")

        return CompiledContext(
            session_id=request.session_id,
            user_profile=user_profile,
            preferences=preferences,
            relevant_memories=other_memories,
            constraints=constraints
        )
