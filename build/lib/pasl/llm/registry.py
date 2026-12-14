from pasl.llm.factory import LLMServiceFactory
from pasl.llm.interface import LLMProvider
from pasl.llm.providers.ollama import OllamaService
from pasl.llm.providers.openai import OpenAIService
from pasl.llm.providers.anthropic import AnthropicService
from pasl.llm.providers.gemini import GeminiService
from pasl.llm.providers.fake import FakeLLMService

def register_all_providers():
    """Register all available LLM provider implementations"""
    LLMServiceFactory.register(LLMProvider.OLLAMA, OllamaService)
    LLMServiceFactory.register(LLMProvider.OPENAI, OpenAIService)
    LLMServiceFactory.register(LLMProvider.ANTHROPIC, AnthropicService)
    LLMServiceFactory.register(LLMProvider.GEMINI, GeminiService)
    LLMServiceFactory.register(LLMProvider.FAKE, FakeLLMService)
