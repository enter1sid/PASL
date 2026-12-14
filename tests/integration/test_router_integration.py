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
from pasl.llm.router import LLMRouter

def mock_embedding_fn(text: str) -> list[float]:
    return [0.0] * 128

@pytest.fixture
def routed_system(tmp_path):
    sqlite_path = tmp_path / "pasl.db"
    lancedb_path = tmp_path / "lancedb"
    lancedb_path.mkdir()
    
    LLMServiceFactory.clear_instances()
    LLMServiceFactory.register(LLMProvider.OLLAMA, FakeLLMService)
    LLMServiceFactory.register(LLMProvider.OPENAI, FakeLLMService)
    
    manager = MemoryManager(sqlite_path, lancedb_path, mock_embedding_fn)
    retriever = MemoryRetriever(manager)
    compiler = ContextCompiler(retriever)
    extractor = MemoryExtractor()
    event_bus = EventBus()
    router = LLMRouter()
    
    controller = PASLController(compiler, manager, extractor, event_bus, router=router)
    return controller, event_bus

@pytest.mark.asyncio
async def test_routing_to_local(routed_system):
    controller, event_bus = routed_system
    
    # Simple query should go to OLLAMA
    await controller.handle_request(user_id="u1", session_id="s1", query="Hello")
    
    history = event_bus.get_history()
    start_event = next(e for e in history if e.event_type.name == "LLM_REQUEST_STARTED")
    assert start_event.payload["provider"] == "ollama"

@pytest.mark.asyncio
async def test_routing_to_cloud(routed_system):
    controller, event_bus = routed_system
    
    # Complex query should go to OPENAI
    await controller.handle_request(user_id="u1", session_id="s1", query="Please analyze this complex architecture in detail")
    
    history = event_bus.get_history()
    start_event = next(e for e in history if e.event_type.name == "LLM_REQUEST_STARTED")
    assert start_event.payload["provider"] == "openai"
