from typing import Any, Dict, List, Optional
from pasl.memory.manager import MemoryManager
from pasl.memory.model import Memory
from pasl.context.compiler import ContextCompiler
from pasl.context.model import ContextRequest

class MCPToolHandlers:
    """Logic for MCP tools, delegating to internal PASL services"""
    def __init__(self, runtime):
        # Access managers directly from the runtime
        # We use getattr to avoid crashes if runtime is not fully started
        self.runtime = runtime

    @property
    def memory_manager(self):
        return getattr(self.runtime, 'memory_manager', None)

    @property
    def context_compiler(self):
        return getattr(self.runtime, 'context_compiler', None)

    def get_user_context(self, user_id: Optional[str] = "default_user", session_id: Optional[str] = "default_session", query: Optional[str] = "") -> Dict[str, Any]:
        """Retrieve the compiled context for the user"""
        if not self.context_compiler:
            return {"error": "Context compiler not initialized"}
        
        request = ContextRequest(
            query=query or "",
            session_id=session_id or "default_session",
            user_id=user_id or "default_user"
        )
        context = self.context_compiler.compile(request)
        return {
            "profile": context.user_profile,
            "preferences": [p.content for p in context.preferences],
            "relevant_memories": [m.content for m in context.relevant_memories],
            "constraints": context.constraints
        }

    def search_memory(self, query: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Perform a semantic search over user memories"""
        if not self.memory_manager:
            return [{"error": "Memory manager not initialized"}]
            
        from pasl.memory.retriever import MemoryRetriever
        retriever = MemoryRetriever(self.memory_manager)
        results = retriever.retrieve(query, limit=limit)
        return [mem.model_dump() for mem in results]

    def get_memory(self, memory_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a specific memory by ID"""
        if not self.memory_manager:
            return {"error": "Memory manager not initialized"}
            
        mem = self.memory_manager.get_memory(memory_id)
        return mem.model_dump() if mem else None

    def store_memory(self, content: str, memory_type: str = "fact", domain: Optional[str] = None) -> str:
        """Store a new memory in the system"""
        if not self.memory_manager:
            return "Error: Memory manager not initialized"
            
        mem = Memory(
            type=memory_type,
            content=content,
            domain=domain,
            source="mcp_tool"
        )
        return self.memory_manager.store_memory(mem)

    def update_memory(self, memory_id: str, content: str, importance: Optional[float] = None) -> bool:
        """Update the content or importance of an existing memory"""
        if not self.memory_manager:
            return False
            
        mem = self.memory_manager.get_memory(memory_id)
        if not mem:
            return False
        
        # Update fields
        updated_data = mem.model_dump()
        updated_data["content"] = content
        if importance is not None:
            updated_data["importance"] = importance
            
        updated_mem = Memory(**updated_data)
        self.memory_manager.store_memory(updated_mem)
        return True

    def get_project_context(self, project_id: str) -> Dict[str, Any]:
        """Retrieve context for a specific project"""
        return {"project_id": project_id, "status": "Project context not yet implemented"}
