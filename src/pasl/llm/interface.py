from abc import ABC, abstractmethod
from enum import Enum
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class LLMProvider(str, Enum):
    OLLAMA = "ollama"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GEMINI = "gemini"
    FAKE = "fake"

class LLMCapabilities(BaseModel):
    streaming: bool = False
    tool_calling: bool = False
    structured_output: bool = False
    vision: bool = False
    embeddings: bool = False
    context_limit: Optional[int] = None

class LLMRequest(BaseModel):
    request_id: str
    session_id: str
    provider: LLMProvider
    model: str
    messages: List[Dict[str, str]] # e.g. [{"role": "user", "content": "..."}]
    tools: Optional[List[Dict[str, Any]]] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

class LLMResponse(BaseModel):
    request_id: str
    provider: LLMProvider
    model: str
    content: str
    usage: Dict[str, int] = Field(default_factory=dict)
    tool_calls: Optional[List[Dict[str, Any]]] = None
    metadata: Dict[str, Any] = Field(default_factory=dict)

class LLMService(ABC):
    """Abstract Base Class for all LLM providers"""
    
    @abstractmethod
    async def process_request(self, request: LLMRequest) -> LLMResponse:
        """Process a normalized request and return a normalized response"""
        pass
    
    @abstractmethod
    def get_capabilities(self, model: str) -> LLMCapabilities:
        """Get capabilities for a specific model"""
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Verify the provider is reachable and functional"""
        pass
