import pytest
import asyncio
from pathlib import Path
from pasl.controller.main import PASLController
from pasl.context.compiler import ContextCompiler
from pasl.memory.manager import MemoryManager
from pasl.memory.extractor import MemoryExtractor
from pasl.memory.retriever import MemoryRetriever
from pasl.events.bus import EventBus
from pasl.events.tracer import RequestTracer
from pasl.llm.interface import LLMProvider
from pasl.llm.factory import LLMServiceFactory
from pasl.llm.providers.fake import FakeLLMService

def mock_embedding_fn(text: str) -> list[float]:
    vec = [0.0] * 128
    if "python" in text.lower():
        vec[0] = 1.0
    return vec

@pytest.fixture
def event_system(tmp_path):
    sqlite_path = tmp_path / "pasl.db"
    lancedb_path = tmp_path / "lancedb"
    lancedb_path.mkdir()
    
    LLMServiceFactory.clear_instances()
    LLMServiceFactory.register(LLMProvider.OLLAMA, FakeLLMService)
    
    manager = MemoryManager(sqlite_path, lancedb_path, mock_embedding_fn)
    retriever = MemoryRetriever(manager)
    compiler = ContextCompiler(retriever)
    extractor = MemoryExtractor()
    event_bus = EventBus()
    
    controller = PASLController(compiler, manager, extractor, event_bus)
    tracer = RequestTracer(event_bus)
    
    return controller, event_bus, tracer

@pytest.mark.asyncio
async def test_request_event_flow(event_system):
    controller, event_bus, tracer = event_system
    
    # Request that triggers memory extraction
    query = "I prefer Python"
    
    # We can't easily get the request_id because it's generated inside handle_request.
    # But we can find it in the event history.
    response = await controller.handle_request(
        user_id="user-1", 
        session_id="sess-1", 
        query=query
    )
    
    history = event_bus.get_history()
    assert len(history) > 0
    
    request_id = history[0].request_id
    trace = tracer.get_trace(request_id)
    
    assert trace is not None
    
    # Verify the sequence of events
    event_types = [e.event_type.name for e in trace.events]
    
    # Expected sequence: 
    # REQUEST_RECEIVED -> MEMORY_CREATED (from query) -> CONTEXT_COMPILED -> LLM_REQUEST_STARTED -> LLM_REQUEST_COMPLETED
    assert "REQUEST_RECEIVED" in event_types
    assert "MEMORY_CREATED" in event_types
    assert "CONTEXT_COMPILED" in event_types
    assert "LLM_REQUEST_STARTED" in event_types
    assert "LLM_REQUEST_COMPLETED" in event_types
    
    # Verify ordering
    assert event_types.index("REQUEST_RECEIVED") < event_types.index("LLM_REQUEST_STARTED")
    assert event_types.index("LLM_REQUEST_STARTED") < event_types.index("LLM_REQUEST_COMPLETED")

def test_trace_reconstruction_dict(event_system):
    controller, event_bus, tracer = event_system
    
    # Mock a manual event sequence for a specific request
    from pasl.events.models import Event, EventType
    rid = "trace-123"
    
    event_bus.publish(Event(event_type=EventType.REQUEST_RECEIVED, request_id=rid, payload={"q": "1"}))
    event_bus.publish(Event(event_type=EventType.CONTEXT_COMPILED, request_id=rid, payload={"c": "ok"}))
    
    trace = tracer.get_trace(rid)
    assert trace is not None
    trace_dict = trace.to_dict()
    
    assert trace_dict["request_id"] == rid
    assert len(trace_dict["timeline"]) == 2
    assert trace_dict["timeline"][0]["event"] == "REQUEST_RECEIVED"
    assert trace_dict["timeline"][1]["event"] == "CONTEXT_COMPILED"
