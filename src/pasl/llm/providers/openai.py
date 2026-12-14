import httpx
import json
from typing import List, Dict, Any, Optional
from pasl.llm.interface import LLMService, LLMRequest, LLMResponse, LLMCapabilities

class OpenAIService(LLMService):
    """OpenAI LLM provider implementation"""
    
    def __init__(self, api_key: str, base_url: str = "https://api.openai.com/v1"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    async def process_request(self, request: LLMRequest) -> LLMResponse:
        """Process request using OpenAI's /chat/completions endpoint"""
        async with httpx.AsyncClient(timeout=60.0) as client:
            headers = {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            }
            payload = {
                "model": request.model,
                "messages": request.messages,
                "tools": request.tools,
                "temperature": request.metadata.get("temperature", 0.7),
                "max_tokens": request.metadata.get("max_tokens", 2048)
            }
            
            try:
                response = await client.post(
                    f"{self.base_url}/chat/completions", 
                    json=payload,
                    headers=headers,
                    timeout=120.0
                )
                response.raise_for_status()
                data = response.json()
                
                # Extract message content
                content = data["choices"][0]["message"]["content"] or ""
                
                # Extract tool calls
                tool_calls = []
                if "tool_calls" in data["choices"][0]["message"]:
                    tool_calls = data["choices"][0]["message"]["tool_calls"]
                
                return LLMResponse(
                    request_id=request.request_id,
                    provider=request.provider,
                    model=request.model,
                    content=content,
                    usage={
                        "prompt_tokens": data["usage"].get("prompt_tokens", 0),
                        "completion_tokens": data["usage"].get("completion_tokens", 0),
                        "total_tokens": data["usage"].get("total_tokens", 0)
                    },
                    tool_calls=tool_calls,
                    metadata=data.get("metadata", {})
                )
            except httpx.HTTPStatusError as e:
                raise RuntimeError(f"OpenAI API error: {e.response.status_code} - {e.response.text}")
            except Exception as e:
                raise RuntimeError(f"Unexpected error communicating with OpenAI: {e}")

    def get_capabilities(self, model: str) -> LLMCapabilities:
        return LLMCapabilities(
            streaming=True,
            tool_calling=True,
            structured_output=True,
            vision=True if "vision" in model.lower() else False,
            embeddings=True
        )

    async def health_check(self) -> bool:
        """Check OpenAI API availability (simple check via models endpoint)"""
        try:
            async with httpx.AsyncClient() as client:
                headers = {"Authorization": f"Bearer {self.api_key}"}
                response = await client.get(f"{self.base_url}/models", headers=headers)
                return response.status_code == 200
        except Exception:
            return False
