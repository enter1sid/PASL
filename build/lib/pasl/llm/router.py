from typing import Optional, Dict, Any
from pasl.llm.interface import LLMProvider, LLMRequest

class LLMRouter:
    """Decides which LLM provider to use based on request complexity and policy"""
    def __init__(self, default_provider: LLMProvider = LLMProvider.OLLAMA):
        self.default_provider = default_provider

    def route(self, query: str, context_size: int) -> LLMProvider:
        """
        Simple routing logic:
        - If query is very long or contains "complex" keywords -> Cloud (OpenAI)
        - Otherwise -> Local (Ollama)
        """
        complex_keywords = ["analyze", "complex", "architect", "detailed", "deep dive"]
        
        if any(kw in query.lower() for kw in complex_keywords):
            return LLMProvider.OPENAI
        
        if len(query) > 500:
            return LLMProvider.OPENAI
            
        if context_size > 10: # a lot of memories retrieved
            return LLMProvider.OPENAI
            
        return self.default_provider
