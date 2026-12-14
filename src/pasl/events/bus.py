import logging
import sqlite3
import json
from datetime import datetime
from typing import Callable, List, Dict, Any, Optional
from pasl.events.models import Event, EventType

logger = logging.getLogger(__name__)

class EventBus:
    """A persistent event bus for decoupled communication"""
    def __init__(self, db_path: Optional[str] = None):
        self._subscribers: Dict[EventType, List[Callable[[Event], Any]]] = {}
        self._history: List[Event] = []
        self.db_path = db_path
        
        if self.db_path:
            self._init_db()

    def _init_db(self):
        """Initialize the events table in SQLite"""
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS events (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT,
                        event_type TEXT,
                        request_id TEXT,
                        payload TEXT
                    )
                """)
                conn.commit()
        except Exception as e:
            logger.error(f"Failed to initialize event DB: {e}")

    def subscribe(self, event_type: EventType, callback: Callable[[Event], Any]):
        """Register a callback for a specific event type"""
        if event_type not in self._subscribers:
            self._subscribers[event_type] = []
        self._subscribers[event_type].append(callback)

    def publish(self, event: Event):
        """Publish an event to all interested subscribers and persist it"""
        self._history.append(event)
        
        if self.db_path:
            try:
                with sqlite3.connect(self.db_path) as conn:
                    conn.execute(
                        "INSERT INTO events (timestamp, event_type, request_id, payload) VALUES (?, ?, ?, ?)",
                        (event.timestamp, event.event_type.value, event.request_id, json.dumps(event.payload))
                    )
                    conn.commit()
            except Exception as e:
                logger.error(f"Failed to persist event: {e}")
        
        subscribers = self._subscribers.get(event.event_type, [])
        for callback in subscribers:
            try:
                callback(event)
            except Exception as e:
                logger.error(f"Error in event subscriber {callback}: {e}")

    def get_history(self, request_id: Optional[str] = None) -> List[Event]:
        """Retrieve event history from DB or memory, optionally filtered by request_id"""
        if not self.db_path:
            if request_id:
                return [e for e in self._history if e.request_id == request_id]
            return self._history

        try:
            with sqlite3.connect(self.db_path) as conn:
                query = "SELECT timestamp, event_type, request_id, payload FROM events"
                params = []
                if request_id:
                    query += " WHERE request_id = ?"
                    params.append(request_id)
                query += " ORDER BY timestamp DESC"
                
                cursor = conn.execute(query, params)
                events = []
                for row in cursor:
                    try:
                        events.append(Event(
                            timestamp=row[0],
                            event_type=EventType(int(row[1])),
                            request_id=row[2],
                            payload=json.loads(row[3])
                        ))
                    except Exception as e:
                        logger.warning(f"Skipping event with invalid data {row[1]}: {e}")
                return events
        except Exception as e:
            logger.error(f"Failed to retrieve event history: {e}")
            return self._history
