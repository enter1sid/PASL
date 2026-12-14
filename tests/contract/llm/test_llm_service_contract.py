import pytest
import asyncio
from pasl.llm.interface import LLMRequest, LLMProvider, LLMResponse, LLMCapabilities
from pasl.llm.providers.fake import FakeLLMService
from pasl.llm.providers.openai import OpenAIService
from pasl.llm.providers.anthropic import AnthropicService
from pasl.llm.providers.gemini import GeminiService

@pytest.mark.asyncio
async def test_process_request_contract(service):
    request = LLMRequest(
        request_id="req-1",
        session_id="sess-1",
        provider=LLMProvider.OLLAMA,
        model="llama3",
        messages=[{"role": "user", "content": "Hello!"}]
    )
    
    # Mock network for cloud providers
    if isinstance(service, (OpenAIService, AnthropicService, GeminiService)):
        from unittest.mock import AsyncMock, MagicMock, patch
        with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
            mock_res = MagicMock()
            mock_res.status_code = 200
            
            # Provider-specific response structures
            if isinstance(service, OpenAIService):
                mock_res.json.return_value = {
                    "choices": [{"message": {"role": "assistant", "content": "Hi!"}}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2}
                }
            elif isinstance(service, AnthropicService):
                mock_res.json.return_value = {
                    "content": [{"type": "text", "text": "Hi!"}],
                    "usage": {"input_tokens": 1, "output_tokens": 1}
                }
            elif isinstance(service, GeminiService):
                mock_res.json.return_value = {
                    "candidates": [{"content": {"parts": [{"text": "Hi!"}]}}],
                    "usageMetadata": {"promptTokenCount": 1, "candidatesTokenCount": 1, "totalTokenCount": 2}
                }
            
            mock_res.raise_for_status = MagicMock()
            mock_post.return_value = mock_res
            response = await service.process_request(request)
    else:
        response = await service.process_request(request)
    
    assert isinstance(response, LLMResponse)
    assert response.request_id == request.request_id
    assert response.provider == request.provider
    assert response.model == request.model
    assert len(response.content) > 0

def test_get_capabilities_contract(service):
    caps = service.get_capabilities("llama3")
    assert isinstance(caps, LLMCapabilities)

@pytest.mark.asyncio
async def test_health_check_contract(service):
    if isinstance(service, (OpenAIService, AnthropicService, GeminiService)):
        from unittest.mock import AsyncMock, MagicMock, patch
        with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
            mock_res = MagicMock()
            mock_res.status_code = 200
            mock_get.return_value = mock_res
            result = await service.health_check()
    else:
        result = await service.health_check()
    assert isinstance(result, bool)

@pytest.fixture(params=[FakeLLMService, OpenAIService, AnthropicService, GeminiService])
def service(request):
    if request.param == OpenAIService:
        return OpenAIService(api_key="sk-test-key")
    if request.param == AnthropicService:
        return AnthropicService(api_key="sk-test-key")
    if request.param == GeminiService:
        return GeminiService(api_key="sk-test-key")
    return request.param()
