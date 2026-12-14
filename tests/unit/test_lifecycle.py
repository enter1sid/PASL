import pytest
import asyncio
from pasl.core.runtime.state import StateManager, RuntimeState
from pasl.core.runtime.lifecycle import LifecycleManager, Component

class MockComponent(Component):
    def __init__(self, name: str, fail_start=False, fail_stop=False):
        super().__init__(name)
        self.fail_start = fail_start
        self.fail_stop = fail_stop
        self.started = False
        self.stopped = False

    async def start(self) -> None:
        if self.fail_start:
            raise RuntimeError(f"{self.name} failed to start")
        self.started = True

    async def stop(self) -> None:
        if self.fail_stop:
            raise RuntimeError(f"{self.name} failed to stop")
        self.stopped = True

@pytest.mark.asyncio
async def test_lifecycle_success():
    state_manager = StateManager()
    lifecycle = LifecycleManager(state_manager)
    
    comp1 = MockComponent("comp1")
    comp2 = MockComponent("comp2")
    
    lifecycle.register_component(comp1)
    lifecycle.register_component(comp2)
    
    await lifecycle.startup()
    assert state_manager.state == RuntimeState.RUNNING
    assert comp1.started and comp2.started
    
    await lifecycle.shutdown()
    assert state_manager.state == RuntimeState.STOPPED
    assert comp1.stopped and comp2.stopped

@pytest.mark.asyncio
async def test_lifecycle_startup_failure():
    state_manager = StateManager()
    lifecycle = LifecycleManager(state_manager)
    
    comp1 = MockComponent("comp1")
    comp2 = MockComponent("comp2", fail_start=True)
    
    lifecycle.register_component(comp1)
    lifecycle.register_component(comp2)
    
    with pytest.raises(RuntimeError, match="comp2 failed to start"):
        await lifecycle.startup()
    
    assert state_manager.state == RuntimeState.STOPPED # Should shutdown and end in STOPPED
    assert comp1.stopped # comp1 was started, so it should be stopped
    assert not comp2.started

@pytest.mark.asyncio
async def test_lifecycle_shutdown_failure():
    state_manager = StateManager()
    lifecycle = LifecycleManager(state_manager)
    
    comp1 = MockComponent("comp1", fail_stop=True)
    lifecycle.register_component(comp1)
    
    await lifecycle.startup()
    await lifecycle.shutdown()
    
    assert state_manager.state == RuntimeState.STOPPED # Should still end in STOPPED
