from pasl.core.runtime.lifecycle import Component
from pasl.core.runtime.runtime import PASLRuntime
from pasl.ui.server import UIServer
import asyncio

class UIComponent(Component):
    """Lifecycle wrapper for the UIServer"""
    def __init__(self, runtime: PASLRuntime):
        super().__init__("UI-Server")
        self.runtime = runtime
        self.ui_server = UIServer(runtime)

    async def start(self) -> None:
        # We start the server in a separate task to not block the runtime startup
        self.server_task = asyncio.create_task(self.ui_server.start())

    async def stop(self) -> None:
        await self.ui_server.stop()
        if hasattr(self, 'server_task'):
            self.server_task.cancel()
