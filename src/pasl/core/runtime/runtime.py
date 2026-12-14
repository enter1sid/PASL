import logging
import sys
from typing import Optional
from pasl.core.config import Config, ConfigManager
from pasl.core.runtime.state import StateManager, StatusReport
from pasl.core.runtime.lifecycle import LifecycleManager
from pasl.events.bus import EventBus
from pasl.events.models import Event, EventType

# Configure logging to use stderr to avoid corrupting MCP stdio streams
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    stream=sys.stderr
)
logger = logging.getLogger(__name__)

class PASLRuntime:
    """The main PASL runtime entry point"""
    def __init__(self, config_path: Optional[str] = None):
        self.config_manager = ConfigManager(config_path=config_path if config_path else None)
        self.config: Optional[Config] = None
        self.state_manager = StateManager()
        self.event_bus: Optional[EventBus] = None
        self.lifecycle_manager = LifecycleManager(self.state_manager)

    async def start(self) -> None:
        """Initializes configuration and starts the runtime"""
        logger.info("Starting PASL Runtime...")
        
        # 0. Register LLM Providers
        from pasl.llm.registry import register_all_providers
        register_all_providers()
        logger.info("LLM Providers registered.")
        
        # 1. Load Configuration
        try:
            self.config = self.config_manager.load()
            logger.info(f"Configuration loaded. Home: {self.config.home_dir}, Port: {self.config.port}")
            
            # Initialize persistent event bus
            from pathlib import Path
            self.event_bus = EventBus(db_path=str(Path(self.config.home_dir) / "memory" / "events.db"))
            logger.info("Persistent event bus initialized.")
        except Exception as e:
            logger.error(f"Failed to initialize configuration: {e}")
            self.state_manager.set_error(f"Config Error: {e}")
            raise e

        # 2. Initialize Core Managers
        from pasl.memory.manager import MemoryManager
        from pasl.memory.retriever import MemoryRetriever
        from pasl.context.compiler import ContextCompiler
        from pathlib import Path
        
        self.memory_manager = MemoryManager(
            sqlite_path=Path(self.config.home_dir) / "memory" / "personal.db",
            lancedb_path=Path(self.config.home_dir) / "embeddings" / "index",
            embedding_fn=lambda x: [0.0]*128 
        )
        self.context_compiler = ContextCompiler(MemoryRetriever(self.memory_manager))
        
        # 3. Start components
        try:
            await self.lifecycle_manager.startup()
            logger.info("PASL Runtime is now RUNNING.")
            
            # Publish global startup event
            self.event_bus.publish(Event(
                event_type=EventType.LLM_REQUEST_STARTED, 
                payload={"status": "ready", "config": self.config.model_dump()}
            ))
        except Exception as e:
            logger.error(f"Runtime startup failed: {e}")
            raise e

    async def stop(self) -> None:
        """Stops the runtime and all its components"""
        logger.info("Stopping PASL Runtime...")
        await self.lifecycle_manager.shutdown()
        logger.info("PASL Runtime stopped.")

    def get_status(self) -> StatusReport:
        """Returns the current status of the runtime"""
        return self.state_manager.get_status()

    def register_component(self, component):
        """Register a component into the runtime lifecycle"""
        self.lifecycle_manager.register_component(component)
