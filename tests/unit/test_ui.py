import pytest
from fastapi.testclient import TestClient
from pasl.ui.server import UIServer
from pasl.memory.manager import MemoryManager
from pasl.memory.model import Memory
from pasl.events.bus import EventBus
from pasl.events.models import Event, EventType
from pathlib import Path

def mock_embedding_fn(text: str) -> list[float]:
    return [0.0] * 128

class MockRuntime:
    def __init__(self, mem_manager, event_bus):
        self.memory_manager = mem_manager
        self.event_bus = event_bus
        
    def get_status(self):
        class Status:
            state = type('S', (), {'name': 'RUNNING'})()
            uptime = 10.0
            error_message = None
        return Status()

@pytest.fixture
def ui_setup(tmp_path):
    sqlite_path = tmp_path / "pasl.db"
    lancedb_path = tmp_path / "lancedb"
    lancedb_path.mkdir()
    
    mem_manager = MemoryManager(sqlite_path, lancedb_path, mock_embedding_fn)
    event_bus = EventBus()
    
    runtime = MockRuntime(mem_manager, event_bus)
    ui_server = UIServer(runtime)
    client = TestClient(ui_server.app)
    
    return client, mem_manager, event_bus

def test_index_route(ui_setup):
    client, _, _ = ui_setup
    response = client.get("/")
    assert response.status_code == 200
    assert "PASL Dashboard" in response.text

def test_memory_route(ui_setup):
    client, mem_manager, _ = ui_setup
    
    # Store a memory
    mem_manager.store_memory(Memory(type="pref", content="I like tea"))
    
    response = client.get("/memory")
    assert response.status_code == 200
    assert "I like tea" in response.text

def test_activity_route(ui_setup):
    client, _, event_bus = ui_setup
    
    # Publish an event
    event_bus.publish(Event(
        event_type=EventType.REQUEST_RECEIVED, 
        request_id="req-1", 
        payload={"query": "hello"}
    ))
    
    response = client.get("/activity")
    assert response.status_code == 200
    assert "req-1" in response.text

def test_trace_route(ui_setup):
    client, _, event_bus = ui_setup
    
    # Publish a sequence for a request
    rid = "req-abc"
    event_bus.publish(Event(event_type=EventType.REQUEST_RECEIVED, request_id=rid))
    event_bus.publish(Event(event_type=EventType.CONTEXT_COMPILED, request_id=rid))
    
    response = client.get(f"/activity/{rid}")
    assert response.status_code == 200
    assert "REQUEST_RECEIVED" in response.text
    assert "CONTEXT_COMPILED" in response.text
