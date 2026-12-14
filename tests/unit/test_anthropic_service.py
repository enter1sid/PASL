import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from pasl.llm.providers.anthropic import AnthropicService
from pasl.llm.interface import LLMRequest, LLMProvider

@pytest.mark.asyncio
async def test_anthropic_process_request_success():
    service = AnthropicService(api_key="sk-test-key")
    request = LLMRequest(
        request_id="req-1",
        session_id="sess-1",
        provider=LLMProvider.ANTHROPIC,
        model="claude-3-opus",
        messages=[{"role": "user", "content": "Hello!"}]
    )
    
    mock_response_json = {
        "content": [{"type": "text", "text": "Hi there from Claude!"}],
        "usage": {"input_tokens": 10, "output_tokens": 20}
    }
    
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_res = MagicMock()
        mock_res.status_code = 200
        mock_res.json.return_value = mock_response_json
        mock_res.raise_for_status = MagicMock()
        mock_post.return_value = mock_res
        
        response = await service.process_request(request)
        
        assert response.content == "Hi there from Claude!"
        assert response.usage["prompt_tokens"] == 10
        assert response.usage["completion_tokens"] == 20

@pytest.mark.asyncio
async def test_anthropic_health_check():
    service = AnthropicService(api_key="sk-test-key")
    assert await service.health_check() is True
