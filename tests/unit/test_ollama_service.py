import pytest
import httpx
from unittest.mock import AsyncMock, MagicMock, patch
from pasl.llm.providers.ollama import OllamaService
from pasl.llm.interface import LLMRequest, LLMProvider

@pytest.mark.asyncio
async def test_ollama_process_request_mock():
    service = OllamaService()
    request = LLMRequest(
        request_id="req-1",
        session_id="sess-1",
        provider=LLMProvider.OLLAMA,
        model="llama3",
        messages=[{"role": "user", "content": "Hello!"}]
    )
    
    mock_response_json = {
        "model": "llama3",
        "message": {"role": "assistant", "content": "Hi there!"},
        "prompt_eval_count": 10,
        "eval_count": 20,
        "metadata": {"some": "meta"}
    }
    
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        # Mock the response object
        mock_res = MagicMock()
        mock_res.status_code = 200
        mock_res.json.return_value = mock_response_json
        mock_res.raise_for_status = MagicMock()
        mock_post.return_value = mock_res
        
        response = await service.process_request(request)
        
        assert response.content == "Hi there!"
        assert response.usage["prompt_tokens"] == 10
        assert response.usage["completion_tokens"] == 20


@pytest.mark.asyncio
async def test_ollama_health_check_success():
    service = OllamaService()
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_res = MagicMock()
        mock_res.status_code = 200
        mock_get.return_value = mock_res
        
        assert await service.health_check() is True

@pytest.mark.asyncio
async def test_ollama_health_check_failure():
    service = OllamaService()
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.side_effect = Exception("Connection refused")
        
        assert await service.health_check() is False
