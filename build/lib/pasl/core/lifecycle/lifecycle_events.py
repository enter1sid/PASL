from typing import Protocol
from pasl.events.bus import EventBus
from pasl.events.models import Event, EventType

class LifecycleEventObserver(Protocol):
    """Interface for components that want to observe runtime lifecycle events"""
    def on_startup_complete(self, event: Event): ...
    def on_shutdown_complete(self, event: Event): ...
