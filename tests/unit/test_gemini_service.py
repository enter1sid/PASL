import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from pasl.llm.providers.gemini import GeminiService
from pasl.llm.interface import LLMRequest, LLMProvider

@pytest.mark.asyncio
async def test_gemini_process_request_success():
    service = GeminiService(api_key="sk-test-key")
    request = LLMRequest(
        request_id="req-1",
        session_id="sess-1",
        provider=LLMProvider.GEMINI,
        model="gemini-pro",
        messages=[{"role": "user", "content": "Hello!"}]
    )
    
    mock_response_json = {
        "candidates": [
            {
                "content": {"parts": [{"text": "Hi there from Gemini!"}]}
            }
        ],
        "usageMetadata": {
            "promptTokenCount": 10,
            "candidatesTokenCount": 20,
            "totalTokenCount": 30
        }
    }
    
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_res = MagicMock()
        mock_res.status_code = 200
        mock_res.json.return_value = mock_response_json
        mock_res.raise_for_status = MagicMock()
        mock_post.return_value = mock_res
        
        response = await service.process_request(request)
        
        assert response.content == "Hi there from Gemini!"
        assert response.usage["prompt_tokens"] == 10
        assert response.usage["completion_tokens"] == 20

@pytest.mark.asyncio
async def test_gemini_health_check_success():
    service = GeminiService(api_key="sk-test-key")
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_res = MagicMock()
        mock_res.status_code = 200
        mock_get.return_value = mock_res
        assert await service.health_check() is True
