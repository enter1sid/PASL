import pytest
from pasl.core.runtime.state import StateManager, RuntimeState

def test_initial_state():
    manager = StateManager()
    assert manager.state == RuntimeState.STOPPED
    assert manager.get_status().state == RuntimeState.STOPPED

def test_state_transitions():
    manager = StateManager()
    
    manager.state = RuntimeState.STARTING
    assert manager.state == RuntimeState.STARTING
    
    manager.state = RuntimeState.RUNNING
    assert manager.state == RuntimeState.RUNNING
    
    manager.state = RuntimeState.STOPPING
    assert manager.state == RuntimeState.STOPPING
    
    manager.state = RuntimeState.STOPPED
    assert manager.state == RuntimeState.STOPPED

def test_error_state():
    manager = StateManager()
    manager.set_error("Critical failure")
    assert manager.state == RuntimeState.ERROR
    assert manager.get_status().error_message == "Critical failure"

def test_uptime_calculation():
    manager = StateManager()
    manager.state = RuntimeState.STARTING
    import time
    time.sleep(0.1)
    status = manager.get_status()
    assert status.uptime >= 0.1
