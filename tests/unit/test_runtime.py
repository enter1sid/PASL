import pytest
import asyncio
from pasl.core.runtime.runtime import PASLRuntime
from pasl.core.runtime.state import RuntimeState
from pasl.core.runtime.lifecycle import Component

class MockComponent(Component):
    async def start(self) -> None: pass
    async def stop(self) -> None: pass

@pytest.mark.asyncio
async def test_runtime_lifecycle():
    runtime = PASLRuntime()
    
    comp = MockComponent("test-comp")
    runtime.register_component(comp)
    
    await runtime.start()
    assert runtime.state_manager.state == RuntimeState.RUNNING
    assert runtime.config is not None
    
    await runtime.stop()
    assert runtime.state_manager.state == RuntimeState.STOPPED

@pytest.mark.asyncio
async def test_runtime_config_failure(tmp_path):
    # Create a corrupted config file
    config_file = tmp_path / "corrupt.json"
    config_file.write_text("invalid json")
    
    runtime = PASLRuntime(config_path=str(config_file))
    
    with pytest.raises(RuntimeError):
        await runtime.start()
    
    assert runtime.state_manager.state == RuntimeState.ERROR
