from typing import Dict, Type, Optional
from pasl.llm.interface import LLMProvider, LLMService

class LLMServiceFactory:
    """Factory for creating and managing LLM provider services"""
    
    _registry: Dict[LLMProvider, Type[LLMService]] = {}
    _instances: Dict[LLMProvider, LLMService] = {}

    @classmethod
    def register(cls, provider: LLMProvider, service_cls: Type[LLMService]):
        """Register a provider implementation"""
        cls._registry[provider] = service_cls

    @classmethod
    def get_service(cls, provider: LLMProvider) -> LLMService:
        """
        Returns a singleton instance of the requested LLM service.
        If not registered, raises a RuntimeError.
        """
        if provider not in cls._registry:
            raise RuntimeError(f"LLM Provider {provider} is not registered.")
        
        if provider not in cls._instances:
            service_cls = cls._registry[provider]
            # We instantiate the service. In a real system, 
            # we might pass config to the constructor.
            cls._instances[provider] = service_cls()
            
        return cls._instances[provider]

    @classmethod
    def clear_instances(cls):
        """Clear singleton instances (useful for testing)"""
        cls._instances.clear()
