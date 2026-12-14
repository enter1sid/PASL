from enum import Enum, auto
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

class RuntimeState(Enum):
    STOPPED = auto()
    STARTING = auto()
    RUNNING = auto()
    STOPPING = auto()
    ERROR = auto()

@dataclass
class StatusReport:
    state: RuntimeState
    uptime: float
    started_at: Optional[datetime]
    error_message: Optional[str] = None

class StateManager:
    """Manages the current state of the PASL runtime"""
    def __init__(self):
        self._state = RuntimeState.STOPPED
        self._started_at: Optional[datetime] = None
        self._error_message: Optional[str] = None

    @property
    def state(self) -> RuntimeState:
        return self._state

    @state.setter
    def state(self, new_state: RuntimeState):
        if new_state == RuntimeState.RUNNING and self._state == RuntimeState.STARTING:
            # Mark actual start time when we transition to RUNNING
            pass 
        
        if new_state == RuntimeState.STARTING:
            self._started_at = datetime.now()
            
        self._state = new_state

    def set_error(self, message: str):
        self._state = RuntimeState.ERROR
        self._error_message = message

    def get_status(self) -> StatusReport:
        uptime = 0.0
        if self._started_at:
            uptime = (datetime.now() - self._started_at).total_seconds()
            
        return StatusReport(
            state=self._state,
            uptime=uptime,
            started_at=self._started_at,
            error_message=self._error_message
        )
