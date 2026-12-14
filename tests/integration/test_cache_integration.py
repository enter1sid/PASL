import pytest
import asyncio
from pathlib import Path
from pasl.controller.main import PASLController
from pasl.context.compiler import ContextCompiler
from pasl.memory.manager import MemoryManager
from pasl.memory.extractor import MemoryExtractor
from pasl.memory.retriever import MemoryRetriever
from pasl.events.bus import EventBus
from pasl.llm.interface import LLMProvider
from pasl.llm.factory import LLMServiceFactory
from pasl.llm.providers.fake import FakeLLMService
from pasl.llm.cache import ResponseCache
from pasl.memory.model import Memory

def mock_embedding_fn(text: str) -> list[float]:
    return [0.0] * 128

@pytest.fixture
def cached_system(tmp_path):
    sqlite_path = tmp_path / "pasl.db"
    lancedb_path = tmp_path / "lancedb"
    lancedb_path.mkdir()
    cache_path = tmp_path / "cache.db"
    
    LLMServiceFactory.clear_instances()
    LLMServiceFactory.register(LLMProvider.OLLAMA, FakeLLMService)
    
    manager = MemoryManager(sqlite_path, lancedb_path, mock_embedding_fn)
    retriever = MemoryRetriever(manager)
    compiler = ContextCompiler(retriever)
    extractor = MemoryExtractor()
    event_bus = EventBus()
    cache = ResponseCache(cache_path)
    
    controller = PASLController(compiler, manager, extractor, event_bus, cache)
    return controller, event_bus

@pytest.mark.asyncio
async def test_cache_hit_flow(cached_system):
    controller, event_bus = cached_system
    
    query = "What is the capital of France?"
    
    # First request - should be a cache miss
    await controller.handle_request(user_id="u1", session_id="s1", query=query)
    history_1 = event_bus.get_history()
    
    completion_event = next(e for e in history_1 if e.event_type.name == "LLM_REQUEST_COMPLETED")
    assert completion_event.payload["cached"] is False
    
    # Second request - should be a cache hit
    event_bus._history.clear()
    await controller.handle_request(user_id="u1", session_id="s1", query=query)
    history_2 = event_bus.get_history()
    
    completion_event_2 = next(e for e in history_2 if e.event_type.name == "LLM_REQUEST_COMPLETED")
    assert completion_event_2.payload["cached"] is True

@pytest.mark.asyncio
async def test_cache_invalidation_on_context_change(cached_system):
    controller, event_bus = cached_system
    
    query = "How should I code?"
    
    # 1. Initial request
    await controller.handle_request(user_id="u1", session_id="s1", query=query)
    
    # 2. Change memory (this changes the compiled context)
    controller.memory_manager.store_memory(Memory(type="preference", content="I prefer Rust"))
    
    # 3. Request again with same query but different context
    event_bus._history.clear()
    await controller.handle_request(user_id="u1", session_id="s1", query=query)
    
    history = event_bus.get_history()
    completion_event = next(e for e in history if e.event_type.name == "LLM_REQUEST_COMPLETED")
    # Should be a miss because context changed
    assert completion_event.payload["cached"] is False
