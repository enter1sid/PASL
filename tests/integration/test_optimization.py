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
from pasl.llm.router import LLMRouter
from pasl.llm.analytics import CostTracker

def mock_embedding_fn(text: str) -> list[float]:
    return [0.0] * 128

@pytest.fixture
def opt_system(tmp_path):
    sqlite_path = tmp_path / "pasl.db"
    lancedb_path = tmp_path / "lancedb"
    lancedb_path.mkdir()
    cache_path = tmp_path / "cache.db"
    
    LLMServiceFactory.clear_instances()
    LLMServiceFactory.register(LLMProvider.OLLAMA, FakeLLMService)
    LLMServiceFactory.register(LLMProvider.OPENAI, FakeLLMService)
    
    manager = MemoryManager(sqlite_path, lancedb_path, mock_embedding_fn)
    retriever = MemoryRetriever(manager)
    compiler = ContextCompiler(retriever)
    extractor = MemoryExtractor()
    event_bus = EventBus()
    cache = ResponseCache(cache_path)
    router = LLMRouter()
    cost_tracker = CostTracker()
    
    controller = PASLController(compiler, manager, extractor, event_bus, cache, router, cost_tracker)
    return controller, cost_tracker, event_bus

@pytest.mark.asyncio
async def test_cache_and_cost_tracking(opt_system):
    controller, cost_tracker, event_bus = opt_system
    
    query = "What is 2+2?"
    
    # First call: Cache Miss, cost incurred
    await controller.handle_request(user_id="u1", session_id="s1", query=query)
    
    # In FakeLLMService, we don't have real costs, but let's check if CostTracker was called.
    # Since FakeLLMService returns 10 prompt and 10 completion tokens, 
    # and Ollama is default (cost 0), we need to force OpenAI to see cost.
    
    # Call with OpenAI
    await controller.handle_request(user_id="u1", session_id="s1", query="Expensive query", provider=LLMProvider.OPENAI)
    cost_before = cost_tracker.get_stats()["total_cost"]
    assert cost_before > 0
    
    # Second call (exact same): Cache Hit, no cost incurred, tokens saved
    event_bus._history.clear()
    await controller.handle_request(user_id="u1", session_id="s1", query="Expensive query", provider=LLMProvider.OPENAI)
    
    completion_event = next(e for e in event_bus.get_history() if e.event_type.name == "LLM_REQUEST_COMPLETED")
    assert completion_event.payload["cached"] is True
    
    stats = cost_tracker.get_stats()
    assert stats["total_tokens_saved"] > 0

@pytest.mark.asyncio
async def test_routing_logic(opt_system):
    controller, _, event_bus = opt_system
    
    # Simple -> Local
    await controller.handle_request(user_id="u1", session_id="s1", query="Hi")
    event_bus._history.clear()
    
    # Complex -> Cloud
    await controller.handle_request(user_id="u1", session_id="s1", query="Analyze the complex architectural patterns of a distributed system")
    
    history = event_bus.get_history()
    start_event = next(e for e in history if e.event_type.name == "LLM_REQUEST_STARTED")
    assert start_event.payload["provider"] == "openai"
