from typing import List, Dict, Any, Optional
from pasl.events.bus import EventBus
from pasl.events.models import Event

class RequestTrace:
    """A reconstructed view of a single request's lifecycle"""
    def __init__(self, request_id: str, events: List[Event]):
        self.request_id = request_id
        self.events = sorted(events, key=lambda e: e.timestamp)
        
    def to_dict(self) -> Dict[str, Any]:
        return {
            "request_id": self.request_id,
            "timeline": [
                {
                    "event": e.event_type.name,
                    "timestamp": e.timestamp,
                    "payload": e.payload
                } for e in self.events
            ]
        }

class RequestTracer:
    """Analyzes the event bus to reconstruct request traces"""
    def __init__(self, event_bus: EventBus):
        self.event_bus = event_bus

    def get_trace(self, request_id: str) -> Optional[RequestTrace]:
        """Rebuilds the trace for a given request ID"""
        events = self.event_bus.get_history(request_id=request_id)
        if not events:
            return None
        return RequestTrace(request_id, events)
