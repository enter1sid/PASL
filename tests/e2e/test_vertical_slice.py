import pytest
import asyncio
from pathlib import Path
from pasl.controller.main import PASLController
from pasl.context.compiler import ContextCompiler
from pasl.memory.manager import MemoryManager
from pasl.memory.extractor import MemoryExtractor
from pasl.memory.retriever import MemoryRetriever
from pasl.llm.interface import LLMProvider
from pasl.llm.factory import LLMServiceFactory
from pasl.llm.providers.fake import FakeLLMService

def mock_embedding_fn(text: str) -> list[float]:
    vec = [0.0] * 128
    if "python" in text.lower():
        vec[0] = 1.0
    if "optimize" in text.lower() or "complexity" in text.lower():
        vec[1] = 1.0
    return vec

@pytest.fixture
def pasl_system(tmp_path):
    # Setup
    sqlite_path = tmp_path / "pasl.db"
    lancedb_path = tmp_path / "lancedb"
    lancedb_path.mkdir()
    
    # LLM Factory setup
    LLMServiceFactory.clear_instances()
    LLMServiceFactory.register(LLMProvider.OLLAMA, FakeLLMService)
    
    # Memory and Context
    manager = MemoryManager(sqlite_path, lancedb_path, mock_embedding_fn)
    retriever = MemoryRetriever(manager)
    compiler = ContextCompiler(retriever)
    extractor = MemoryExtractor()
    
    # Controller
    controller = PASLController(compiler, manager, extractor)
    
    return controller, manager

@pytest.mark.asyncio
async def test_full_vertical_slice(pasl_system):
    controller, manager = pasl_system
    user_id = "user-123"
    session_1 = "sess-1"
    session_2 = "sess-2"
    
    # --- Conversation 1: Store a preference ---
    query_1 = "I prefer Python solutions with good time and space complexity"
    response_1 = await controller.handle_request(
        user_id=user_id, 
        session_id=session_1, 
        query=query_1
    )
    
    # Verify memory was extracted and stored
    # The MemoryExtractor looks for "prefer"
    memories = manager.list_all(memory_type="preference")
    assert len(memories) == 1
    assert "Python" in memories[0].content
    assert "complexity" in memories[0].content
    
    # --- Conversation 2: Retrieve and use preference ---
    query_2 = "How should I optimize this Python loop?"
    
    response_2 = await controller.handle_request(
        user_id=user_id, 
        session_id=session_2, 
        query=query_2
    )
    
    # Verify that the preference was included in the system message
    service = LLMServiceFactory.get_service(LLMProvider.OLLAMA)
    last_req = service.last_request
    
    assert last_req is not None
    system_msg = last_req.messages[0]["content"]
    assert "User preference: I prefer Python solutions with good time and space complexity" in system_msg
    
    assert response_2.content == "Acknowledged."
    assert response_2.provider == LLMProvider.OLLAMA
