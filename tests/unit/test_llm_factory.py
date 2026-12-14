import pytest
from pasl.llm.interface import LLMProvider
from pasl.llm.factory import LLMServiceFactory
from pasl.llm.providers.fake import FakeLLMService
from pasl.llm.providers.ollama import OllamaService

def test_factory_registration_and_retrieval():
    LLMServiceFactory.clear_instances()
    
    # Register fake service
    LLMServiceFactory.register(LLMProvider.OLLAMA, FakeLLMService)
    
    # Get service
    service = LLMServiceFactory.get_service(LLMProvider.OLLAMA)
    assert isinstance(service, FakeLLMService)
    
    # Verify singleton behavior
    service2 = LLMServiceFactory.get_service(LLMProvider.OLLAMA)
    assert service is service2

def test_factory_unregistered_provider():
    LLMServiceFactory.clear_instances()
    
    with pytest.raises(RuntimeError, match="not registered"):
        LLMServiceFactory.get_service(LLMProvider.OPENAI)

def test_factory_provider_switch():
    LLMServiceFactory.clear_instances()
    
    # Register two different providers
    class AnotherFakeService:
        pass
        
    LLMServiceFactory.register(LLMProvider.OLLAMA, FakeLLMService)
    LLMServiceFactory.register(LLMProvider.OPENAI, AnotherFakeService)
    
    s1 = LLMServiceFactory.get_service(LLMProvider.OLLAMA)
    s2 = LLMServiceFactory.get_service(LLMProvider.OPENAI)
    
    assert isinstance(s1, FakeLLMService)
    assert isinstance(s2, AnotherFakeService)
