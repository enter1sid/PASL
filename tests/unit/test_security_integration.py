import pytest
from fastapi.testclient import TestClient
from pasl.ui.server import UIServer
from pasl.core.runtime.runtime import PASLRuntime
from pasl.core.runtime.state import StateManager
from pasl.memory.manager import MemoryManager
from pasl.events.bus import EventBus
from pasl.memory.model import Memory
from pathlib import Path

def mock_embedding_fn(text: str) -> list[float]:
    return [0.0] * 128

@pytest.fixture
def ui_security_app(tmp_path):
    sqlite_path = tmp_path / "pasl.db"
    lancedb_path = tmp_path / "lancedb"
    lancedb_path.mkdir()
    
    # Mock runtime
    class MockRuntime:
        def __init__(self):
            self.memory_manager = MemoryManager(sqlite_path, lancedb_path, mock_embedding_fn)
            self.event_bus = EventBus()
            self.get_status = lambda: type('S', (), {'state': type('S', (), {'name': 'RUNNING'})(), 'uptime': 10.0, 'error_message': None})()
            
    runtime = MockRuntime()
    ui_server = UIServer(runtime)
    return TestClient(ui_server.app), runtime

def test_ui_redaction(ui_security_app):
    client, runtime = ui_security_app
    
    # Store a memory containing a secret
    runtime.memory_manager.store_memory(Memory(
        type="fact", 
        content="My API key is sk-123456789012345678901234567890123456"
    ))
    
    response = client.get("/memory")
    assert response.status_code == 200
    assert "sk-123456789012345678901234567890123456" not in response.text
    assert "[REDACTED]" in response.text

def test_ui_redaction_activity(ui_security_app):
    client, runtime = ui_security_app
    
    # Create an event with a secret in payload
    from pasl.events.models import Event, EventType
    runtime.event_bus.publish(Event(
        event_type=EventType.REQUEST_RECEIVED,
        request_id="req-secret",
        payload={"query": "My key is sk-123456789012345678901234567890123456"}
    ))
    
    response = client.get("/activity/req-secret")
    assert response.status_code == 200
    assert "sk-123456789012345678901234567890123456" not in response.text
    assert "[REDACTED]" in response.text
