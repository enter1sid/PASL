from pydantic import BaseModel, Field
from typing import Optional, Dict, Any
from datetime import datetime
import uuid

class Memory(BaseModel):
    """Represents a single piece of user knowledge"""
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    type: str # e.g., "preference", "fact", "skill", "decision"
    domain: Optional[str] = None # e.g., "programming", "health", "finance"
    subject: Optional[str] = None # e.g., "python", "diabetes", "budgeting"
    content: str
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)
    importance: float = Field(default=0.5, ge=0.0, le=1.0)
    created_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    source: Optional[str] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return self.model_dump()
