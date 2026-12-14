from abc import ABC, abstractmethod
import logging
from typing import List, Dict
from pasl.core.runtime.state import StateManager, RuntimeState

logger = logging.getLogger(__name__)

class Component(ABC):
    """Base class for all PASL runtime components"""
    def __init__(self, name: str):
        self.name = name
        self.is_started = False

    @abstractmethod
    async def start(self) -> None:
        """Initialize the component"""
        pass

    @abstractmethod
    async def stop(self) -> None:
        """Shutdown the component"""
        pass

class LifecycleManager:
    """Handles sequential startup and shutdown of runtime components"""
    def __init__(self, state_manager: StateManager):
        self.state_manager = state_manager
        self.components: List[Component] = []

    def register_component(self, component: Component):
        """Register a component for lifecycle management"""
        self.components.append(component)

    async def startup(self) -> None:
        """Starts all registered components in order"""
        self.state_manager.state = RuntimeState.STARTING
        try:
            for component in self.components:
                logger.info(f"Starting component: {component.name}")
                await component.start()
                component.is_started = True
            
            self.state_manager.state = RuntimeState.RUNNING
        except Exception as e:
            logger.error(f"Startup failed: {e}")
            self.state_manager.set_error(str(e))
            await self.shutdown()
            raise e

    async def shutdown(self) -> None:
        """Stops all started components in reverse order"""
        if self.state_manager.state != RuntimeState.STOPPED:
            self.state_manager.state = RuntimeState.STOPPING
        
        try:
            # Stop in reverse order of startup
            for component in reversed(self.components):
                if component.is_started:
                    logger.info(f"Stopping component: {component.name}")
                    await component.stop()
                    component.is_started = False
        except Exception as e:
            logger.error(f"Shutdown error: {e}")
        finally:
            self.state_manager.state = RuntimeState.STOPPED
