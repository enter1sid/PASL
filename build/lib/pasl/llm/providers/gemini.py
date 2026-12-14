import httpx
import json
from typing import List, Dict, Any, Optional
from pasl.llm.interface import LLMService, LLMRequest, LLMResponse, LLMCapabilities

class GeminiService(LLMService):
    """Google Gemini provider implementation"""
    
    def __init__(self, api_key: str, base_url: str = "https://generativelanguage.googleapis.com/v1beta"):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")

    async def process_request(self, request: LLMRequest) -> LLMResponse:
        """Process request using Gemini's generateContent endpoint"""
        async with httpx.AsyncClient(timeout=60.0) as client:
            # Gemini uses a different structure for messages and system instructions
            system_instruction = None
            messages = []
            
            for msg in request.messages:
                if msg["role"] == "system":
                    system_instruction = msg["content"]
                else:
                    # Map roles: user -> user, assistant -> model
                    role = "model" if msg["role"] == "assistant" else "user"
                    messages.append({"role": role, "parts": [{"text": msg["content"]}]})
            
            payload = {
                "contents": messages,
            }
            
            if system_instruction:
                payload["system_instruction"] = {"parts": [{"text": system_instruction}]}
            
            # Add generation config
            payload["generationConfig"] = {
                "temperature": request.metadata.get("temperature", 0.7),
                "maxOutputTokens": request.metadata.get("max_tokens", 2048),
            }
            
            url = f"{self.base_url}/models/{request.model}:generateContent?key={self.api_key}"
            
            try:
                response = await client.post(url, json=payload, timeout=120.0)
                response.raise_for_status()
                data = response.json()
                
                # Extract content
                candidate = data["candidates"][0]
                content = candidate["content"]["parts"][0]["text"]
                
                # Gemini usage is in a separate field
                usage = data.get("usageMetadata", {})
                
                return LLMResponse(
                    request_id=request.request_id,
                    provider=request.provider,
                    model=request.model,
                    content=content,
                    usage={
                        "prompt_tokens": usage.get("promptTokenCount", 0),
                        "completion_tokens": usage.get("candidatesTokenCount", 0),
                        "total_tokens": usage.get("totalTokenCount", 0)
                    },
                    metadata=data.get("metadata", {})
                )
            except httpx.HTTPStatusError as e:
                raise RuntimeError(f"Gemini API error: {e.response.status_code} - {e.response.text}")
            except Exception as e:
                raise RuntimeError(f"Unexpected error communicating with Gemini: {e}")

    def get_capabilities(self, model: str) -> LLMCapabilities:
        return LLMCapabilities(
            streaming=True,
            tool_calling=True,
            structured_output=True,
            vision=True,
            embeddings=True
        )

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient() as client:
                # Simple check to see if the API is responsive
                url = f"{self.base_url}/models?key={self.api_key}"
                response = await client.get(url)
                return response.status_code == 200
        except Exception:
            return False
