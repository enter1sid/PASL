import pytest
from pasl.events.models import Event, EventType
from pasl.events.bus import EventBus

def test_event_publish_subscribe():
    bus = EventBus()
    received_events = []
    
    def callback(event):
        received_events.append(event)
    
    bus.subscribe(EventType.REQUEST_RECEIVED, callback)
    
    event = Event(event_type=EventType.REQUEST_RECEIVED, payload={"query": "hello"})
    bus.publish(event)
    
    assert len(received_events) == 1
    assert received_events[0].event_type == EventType.REQUEST_RECEIVED
    assert received_events[0].payload["query"] == "hello"

def test_event_history():
    bus = EventBus()
    
    e1 = Event(event_type=EventType.REQUEST_RECEIVED, request_id="req-1")
    e2 = Event(event_type=EventType.MEMORY_SEARCHED, request_id="req-1")
    e3 = Event(event_type=EventType.REQUEST_RECEIVED, request_id="req-2")
    
    bus.publish(e1)
    bus.publish(e2)
    bus.publish(e3)
    
    assert len(bus.get_history()) == 3
    assert len(bus.get_history(request_id="req-1")) == 2
    assert len(bus.get_history(request_id="req-2")) == 1

def test_subscriber_isolation():
    bus = EventBus()
    received = []
    
    def callback(event):
        received.append(event)
        
    bus.subscribe(EventType.REQUEST_RECEIVED, callback)
    
    # Publish a different event type
    bus.publish(Event(event_type=EventType.MEMORY_SEARCHED))
    
    assert len(received) == 0
