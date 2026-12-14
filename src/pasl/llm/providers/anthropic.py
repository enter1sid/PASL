import httpx
import json
from typing import List, Dict, Any, Optional
from pasl.llm.interface import LLMService, LLMRequest, LLMResponse, LLMCapabilities

class AnthropicService(LLMService):
    """Anthropic Claude provider implementation"""
    
    def __init__(self, api_key: str, base_url: str = "https://api.anthropic.com/v1"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    async def process_request(self, request: LLMRequest) -> LLMResponse:
        """Process request using Anthropic's /messages endpoint"""
        async with httpx.AsyncClient(timeout=60.0) as client:
            headers = {
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "Content-Type": "application/json"
            }
            
            # Anthropic separates system prompt from messages
            system_prompt = ""
            messages = []
            for msg in request.messages:
                if msg["role"] == "system":
                    system_prompt = msg["content"]
                else:
                    messages.append(msg)
            
            payload = {
                "model": request.model,
                "system": system_prompt,
                "messages": messages,
                "max_tokens": request.metadata.get("max_tokens", 2048),
                "temperature": request.metadata.get("temperature", 0.7),
            }
            
            if request.tools:
                payload["tools"] = request.tools
            
            try:
                response = await client.post(
                    f"{self.base_url}/messages", 
                    json=payload,
                    headers=headers,
                    timeout=120.0
                )
                response.raise_for_status()
                data = response.json()
                
                # Anthropic returns a list of content blocks
                content_blocks = data["content"]
                text_content = ""
                tool_calls = []
                
                for block in content_blocks:
                    if block["type"] == "text":
                        text_content += block["text"]
                    elif block["type"] == "tool_use":
                        tool_calls.append(block)
                
                return LLMResponse(
                    request_id=request.request_id,
                    provider=request.provider,
                    model=request.model,
                    content=text_content,
                    usage={
                        "prompt_tokens": data["usage"]["input_tokens"],
                        "completion_tokens": data["usage"]["output_tokens"],
                        "total_tokens": data["usage"]["input_tokens"] + data["usage"]["output_tokens"]
                    },
                    tool_calls=tool_calls,
                    metadata=data.get("metadata", {})
                )
            except httpx.HTTPStatusError as e:
                raise RuntimeError(f"Anthropic API error: {e.response.status_code} - {e.response.text}")
            except Exception as e:
                raise RuntimeError(f"Unexpected error communicating with Anthropic: {e}")

    def get_capabilities(self, model: str) -> LLMCapabilities:
        return LLMCapabilities(
            streaming=True,
            tool_calling=True,
            structured_output=True,
            vision=True if "vision" in model.lower() else False,
            embeddings=False # Anthropic doesn't provide a general embeddings API in the same way
        )

    async def health_check(self) -> bool:
        # Anthropic doesn't have a simple /models endpoint like OpenAI
        # We'll simulate a health check or use a minimal request if available.
        # For now, return True as we assume connectivity if keys are provided.
        return True
