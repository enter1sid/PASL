import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from pasl.llm.providers.openai import OpenAIService
from pasl.llm.interface import LLMRequest, LLMProvider

@pytest.mark.asyncio
async def test_openai_process_request_success():
    service = OpenAIService(api_key="sk-test-key")
    request = LLMRequest(
        request_id="req-1",
        session_id="sess-1",
        provider=LLMProvider.OPENAI,
        model="gpt-4",
        messages=[{"role": "user", "content": "Hello!"}]
    )
    
    mock_response_json = {
        "choices": [
            {
                "message": {"role": "assistant", "content": "Hi there!"},
                "finish_reason": "stop"
            }
        ],
        "usage": {
            "prompt_tokens": 10,
            "completion_tokens": 20,
            "total_tokens": 30
        }
    }
    
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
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
async def test_openai_process_request_tool_calls():
    service = OpenAIService(api_key="sk-test-key")
    request = LLMRequest(
        request_id="req-1",
        session_id="sess-1",
        provider=LLMProvider.OPENAI,
        model="gpt-4",
        messages=[{"role": "user", "content": "Search memory"}]
    )
    
    mock_response_json = {
        "choices": [
            {
                "message": {
                    "role": "assistant", 
                    "content": None,
                    "tool_calls": [{"id": "call-1", "function": {"name": "search_memory", "arguments": "{}"}}]
                }
            }
        ],
        "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20}
    }
    
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_res = MagicMock()
        mock_res.status_code = 200
        mock_res.json.return_value = mock_response_json
        mock_res.raise_for_status = MagicMock()
        mock_post.return_value = mock_res
        
        response = await service.process_request(request)
        assert len(response.tool_calls) == 1
        assert response.tool_calls[0]["id"] == "call-1"

@pytest.mark.asyncio
async def test_openai_health_check_success():
    service = OpenAIService(api_key="sk-test-key")
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_res = MagicMock()
        mock_res.status_code = 200
        mock_get.return_value = mock_res
        assert await service.health_check() is True

@pytest.mark.asyncio
async def test_openai_health_check_failure():
    service = OpenAIService(api_key="sk-test-key")
    with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
        mock_get.side_effect = Exception("Network error")
        assert await service.health_check() is False
