from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from pasl.memory.model import Memory

class ContextRequest(BaseModel):
    """Request for context compilation"""
    query: str
    session_id: str
    user_id: str
    domain_filter: Optional[str] = None
    min_importance: float = 0.0
    max_memories: int = 10
    max_distance: float = 1.0
    include_profile: bool = True
    include_preferences: bool = True
    include_project_context: bool = False

class CompiledContext(BaseModel):
    """Provider-independent intermediate representation of user context"""
    session_id: str
    user_profile: Dict[str, Any] = Field(default_factory=dict)
    preferences: List[Memory] = Field(default_factory=list)
    relevant_memories: List[Memory] = Field(default_factory=list)
    project_context: Optional[Dict[str, Any]] = None
    constraints: List[str] = Field(default_factory=list)
    
    def __str__(self):
        parts = []
        if self.user_profile:
            parts.append(f"User Profile: {self.user_profile}")
        if self.preferences:
            parts.append("User Preferences:")
            for p in self.preferences:
                parts.append(f"- {p.content}")
        if self.relevant_memories:
            parts.append("Relevant Knowledge:")
            for m in self.relevant_memories:
                parts.append(f"- {m.content}")
        if self.constraints:
            parts.append("Constraints:")
            for c in self.constraints:
                parts.append(f"- {c}")
        return "\n".join(parts)
