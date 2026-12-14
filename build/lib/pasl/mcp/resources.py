from typing import Any, Dict, Optional
from pasl.memory.manager import MemoryManager
from pasl.core.runtime.state import StateManager

class MCPResourceHandlers:
    """Logic for MCP resources, exposing internal state as URIs"""
    def __init__(self, runtime):
        # Access managers directly from the runtime
        self.memory_manager = runtime.memory_manager
        self.state_manager = runtime.state_manager


    def get_resource(self, uri: str) -> Optional[Dict[str, Any]]:
        """Route URI requests to internal data sources"""
        if uri.startswith("user://profile"):
            # Mock profile
            return {"profile": {"name": "User", "role": "Human", "id": "user-123"}}
        
        elif uri.startswith("user://preferences"):
            prefs = self.memory_manager.list_all(memory_type="preference")
            return {"preferences": [p.content for p in prefs]}
            
        elif uri.startswith("user://projects"):
            return {"projects": []} # Placeholder
            
        elif uri.startswith("runtime://status"):
            status = self.state_manager.get_status()
            return {
                "state": status.state.name,
                "uptime": status.uptime,
                "error": status.error_message
            }
            
        return None
