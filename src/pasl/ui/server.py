import uvicorn
import os
from fastapi import FastAPI, Request, Depends
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from typing import Optional, Dict, Any, List
import asyncio
from jinja2 import Environment, FileSystemLoader
from pydantic import BaseModel

from pasl.core.runtime.runtime import PASLRuntime
from pasl.events.bus import EventBus
from pasl.events.tracer import RequestTracer
from pasl.memory.manager import MemoryManager
from pasl.core.security import SecurityManager

class UIServer:
    """PASL Local UI Server implementation"""
    def __init__(self, runtime: PASLRuntime, host: str = "127.0.0.1", port: int = 1567):
        self.runtime = runtime
        self.host = host
        self.port = port
        
        self.app = FastAPI(title="PASL Dashboard")
        # Resolve paths relative to this file's location
        base_dir = os.path.dirname(os.path.abspath(__file__))
        templates_dir = os.path.join(base_dir, "templates")
        static_dir = os.path.join(base_dir, "static")
        
        self.env = Environment(loader=FileSystemLoader(templates_dir))
        self.app.mount("/static", StaticFiles(directory=static_dir), name="static")
        
        self._setup_routes()

    def _redact_recursive(self, data: Any) -> Any:
        """Recursively redact secrets from nested structures including Pydantic models"""
        if isinstance(data, str):
            return SecurityManager.redact_secrets(data)
        elif isinstance(data, list):
            return [self._redact_recursive(item) for item in data]
        elif isinstance(data, dict):
            return {k: self._redact_recursive(v) for k, v in data.items()}
        elif isinstance(data, BaseModel):
            # Convert Pydantic model to dict and redact
            return self._redact_recursive(data.model_dump())
        return data

    def render(self, template_name: str, context: Dict[str, Any]) -> HTMLResponse:
        """Helper to render jinja2 templates to HTMLResponse with redaction"""
        redacted_context = self._redact_recursive(context)
        template = self.env.get_template(template_name)
        content = template.render(**redacted_context)
        return HTMLResponse(content=content)

    def _setup_routes(self):
        @self.app.get("/", response_class=HTMLResponse)
        async def index(request: Request):
            status = self.runtime.get_status()
            history = self.runtime.event_bus.get_history()
            metrics = {
                "total_requests": len([e for e in history if e.event_type.name == "REQUEST_RECEIVED"]),
                "memories_created": len([e for e in history if e.event_type.name == "MEMORY_CREATED"]),
                "state": status.state.name,
                "uptime": f"{status.uptime:.2f}s"
            }
            return self.render("index.html", {
                "metrics": metrics,
                "status": status
            })

        @self.app.get("/activity", response_class=HTMLResponse)
        async def activity(request: Request):
            history = self.runtime.event_bus.get_history()
            traces = {}
            for event in history:
                if event.request_id:
                    if event.request_id not in traces:
                        traces[event.request_id] = []
                    traces[event.request_id].append(event)
            
            sorted_trace_ids = sorted(
                traces.keys(), 
                key=lambda rid: max(e.timestamp for e in traces[rid]), 
                reverse=True
            )
            
            return self.render("activity.html", {
                "trace_ids": sorted_trace_ids,
                "traces": traces
            })

        @self.app.get("/activity/{request_id}", response_class=HTMLResponse)
        async def trace_detail(request: Request, request_id: str):
            tracer = RequestTracer(self.runtime.event_bus)
            trace = tracer.get_trace(request_id)
            if not trace:
                return HTMLResponse(content="Trace not found", status_code=404)
            
            return self.render("trace.html", {
                "trace": trace.to_dict()
            })

        @self.app.get("/memory", response_class=HTMLResponse)
        async def memory(request: Request):
            memories = self.runtime.memory_manager.list_all()
            return self.render("memory.html", {
                "memories": memories
            })

    async def start(self):
        """Start the Uvicorn server"""
        config = uvicorn.Config(
            app=self.app, 
            host=self.host, 
            port=self.port, 
            log_level="info",
            loop="asyncio"
        )
        self.server = uvicorn.Server(config)
        await self.server.serve()

    async def stop(self):
        """Stop the Uvicorn server"""
        if hasattr(self, 'server'):
            self.server.should_exit = True
