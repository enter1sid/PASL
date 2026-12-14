from enum import Enum, auto
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Any, Dict, Optional
import uuid

class EventType(Enum):
    REQUEST_RECEIVED = auto()
    MEMORY_SEARCHED = auto()
    MEMORY_CREATED = auto()
    MEMORY_UPDATED = auto()
    CONTEXT_COMPILED = auto()
    LLM_REQUEST_STARTED = auto()
    LLM_REQUEST_COMPLETED = auto()
    TOOL_STARTED = auto()
    TOOL_COMPLETED = auto()
    ERROR = auto()

class Event(BaseModel):
    """A provider-independent runtime event"""
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = Field(default_factory=lambda: datetime.utcnow().isoformat())
    event_type: EventType
    request_id: Optional[str] = None
    session_id: Optional[str] = None
    user_id: Optional[str] = None
    payload: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)
