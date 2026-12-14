from pasl.llm.interface import LLMService, LLMRequest, LLMResponse, LLMCapabilities

class FakeLLMService(LLMService):
    """Deterministic LLM service for testing"""
    def __init__(self):
        self.last_request = None
    
    async def process_request(self, request: LLMRequest) -> LLMResponse:
        self.last_request = request
        # Simple neutral response to avoid triggering memory extractor
        return LLMResponse(
            request_id=request.request_id,
            provider=request.provider,
            model=request.model,
            content="Acknowledged.",
            usage={"prompt_tokens": 10, "completion_tokens": 10}
        )

    
    def get_capabilities(self, model: str) -> LLMCapabilities:
        return LLMCapabilities(
            streaming=True,
            tool_calling=True,
            structured_output=True,
            vision=False,
            embeddings=True
        )
    
    async def health_check(self) -> bool:
        return True
