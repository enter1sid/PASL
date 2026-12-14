import httpx
import json
from typing import List, Dict, Any, Optional
from pasl.llm.interface import LLMService, LLMRequest, LLMResponse, LLMCapabilities

class OllamaService(LLMService):
    """Ollama LLM provider implementation"""
    
    def __init__(self, base_url: str = "http://localhost:11434"):
        self.base_url = base_url.rstrip("/")

    async def process_request(self, request: LLMRequest) -> LLMResponse:
        """Process request using Ollama's /api/chat endpoint"""
        async with httpx.AsyncClient(timeout=60.0) as client:
            payload = {
                "model": request.model,
                "messages": request.messages,
                "stream": False,
                "options": request.metadata.get("options", {})
            }
            
            try:
                response = await client.post(
                    f"{self.base_url}/api/chat", 
                    json=payload,
                    timeout=120.0
                )
                response.raise_for_status()
                data = response.json()
                
                return LLMResponse(
                    request_id=request.request_id,
                    provider=request.provider,
                    model=request.model,
                    content=data["message"]["content"],
                    usage={
                        "prompt_tokens": data.get("prompt_eval_count", 0),
                        "completion_tokens": data.get("eval_count", 0),
                        "total_tokens": data.get("prompt_eval_count", 0) + data.get("eval_count", 0)
                    },
                    metadata=data.get("metadata", {})
                )
            except httpx.HTTPStatusError as e:
                raise RuntimeError(f"Ollama API error: {e.response.status_code} - {e.response.text}")
            except Exception as e:
                raise RuntimeError(f"Unexpected error communicating with Ollama: {e}")

    def get_capabilities(self, model: str) -> LLMCapabilities:
        # In a real implementation, we might query Ollama for model capabilities
        return LLMCapabilities(
            streaming=True,
            tool_calling=True,
            structured_output=True,
            vision=False,
            embeddings=True
        )

    async def health_check(self) -> bool:
        """Verify Ollama is running by calling /api/tags"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.base_url}/api/tags")
                return response.status_code == 200
        except Exception:
            return False
