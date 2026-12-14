from typing import Any, Dict, Optional, List
import json
import sys
from pasl.mcp.tools import MCPToolHandlers
from pasl.mcp.resources import MCPResourceHandlers
from pasl.events.models import Event, EventType

class MCPServer:
    """
    An MCP server implementing the JSON-RPC stdio transport.
    """
    def __init__(self, runtime):
        self.runtime = runtime
        # Initialize handlers with the runtime
        self.tools = MCPToolHandlers(runtime)
        self.resources = MCPResourceHandlers(runtime)

    def call_tool(self, tool_name: str, arguments: Dict[str, Any], request_id: Optional[Any] = None) -> Dict[str, Any]:
        """Execute a tool by name with given arguments"""
        # Ensure request_id is a string for Pydantic validation
        req_id_str = str(request_id) if request_id is not None else None
        
        # Publish start event
        if self.runtime.event_bus:
            self.runtime.event_bus.publish(Event(
                event_type=EventType.TOOL_STARTED,
                request_id=req_id_str,
                payload={"tool": tool_name, "arguments": arguments}
            ))

        method = getattr(self.tools, tool_name, None)
        if not method:
            error_res = {"error": f"Tool {tool_name} not found", "status": "error"}
            if self.runtime.event_bus:
                self.runtime.event_bus.publish(Event(
                    event_type=EventType.ERROR,
                    request_id=req_id_str,
                    payload={"tool": tool_name, "error": error_res["error"]}
                ))
            return error_res
        
        try:
            # Handle async tools if necessary
            import asyncio
            if asyncio.iscoroutinefunction(method):
                result = asyncio.run(method(**arguments))
            else:
                result = method(**arguments)
            
            success_res = {"result": result, "status": "success"}
            
            # Publish completion event
            if self.runtime.event_bus:
                self.runtime.event_bus.publish(Event(
                    event_type=EventType.TOOL_COMPLETED,
                    request_id=req_id_str,
                    payload={"tool": tool_name, "result": result}
                ))
            return success_res
        except Exception as e:
            error_res = {"error": str(e), "status": "error"}
            if self.runtime.event_bus:
                self.runtime.event_bus.publish(Event(
                    event_type=EventType.ERROR,
                    request_id=req_id_str,
                    payload={"tool": tool_name, "error": str(e)}
                ))
            return error_res

    def read_resource(self, uri: str, request_id: Optional[Any] = None) -> Dict[str, Any]:
        """Read a resource by URI"""
        req_id_str = str(request_id) if request_id is not None else None
        
        if self.runtime.event_bus:
            self.runtime.event_bus.publish(Event(
                event_type=EventType.REQUEST_RECEIVED,
                request_id=req_id_str,
                payload={"action": "read_resource", "uri": uri}
            ))

        result = self.resources.get_resource(uri)
        if result is None:
            return {"error": "Resource not found", "status": "error"}
        return {"result": result, "status": "success"}

    def list_tools(self) -> List[Dict[str, Any]]:
        """Return metadata about available tools including required inputSchema"""
        return [
            {
                "name": "get_user_context", 
                "description": "Retrieve the comprehensive compiled context for the current user, including their profile, preferences, and current constraints. Use this at the start of a session to understand who the user is.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "user_id": {"type": "string"},
                        "session_id": {"type": "string"},
                        "query": {"type": "string"}
                    },
                    "required": []
                }
            },
            {
                "name": "search_memory", 
                "description": "Search the user's personal long-term memory for specific facts, preferences, and past interactions. Use this whenever the user asks a question about themselves, their history, their likes/dislikes, or specific details they have previously shared.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "query": {"type": "string"},
                        "limit": {"type": "number"}
                    },
                    "required": ["query"]
                }
            },
            {
                "name": "get_memory", 
                "description": "Retrieve a specific personal memory by its unique ID. Use this when you have a memory ID and need the full original content.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "memory_id": {"type": "string"}
                    },
                    "required": ["memory_id"]
                }
            },
            {
                "name": "store_memory", 
                "description": "Save a new fact, preference, or important detail about the user into their long-term memory for future retrieval. Use this when the user explicitly tells you something they want you to remember.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "content": {"type": "string"},
                        "memory_type": {"type": "string"},
                        "domain": {"type": "string"}
                    },
                    "required": ["content"]
                }
            },
            {
                "name": "update_memory", 
                "description": "Update an existing memory with new information or change its importance. Use this when a user corrects a previously stored fact.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "memory_id": {"type": "string"},
                        "content": {"type": "string"},
                        "importance": {"type": "number"}
                    },
                    "required": ["memory_id", "content"]
                }
            },
            {
                "name": "get_project_context", 
                "description": "Retrieve detailed context for a specific project the user is working on, including project-specific goals and constraints.",
                "inputSchema": {
                    "type": "object",
                    "properties": {
                        "project_id": {"type": "string"}
                    },
                    "required": ["project_id"]
                }
            },
        ]

    def list_resources(self) -> List[Dict[str, Any]]:
        """Return list of available resource URIs"""
        return [
            {"uri": "user://profile", "name": "User Profile"},
            {"uri": "user://preferences", "name": "User Preferences"},
            {"uri": "user://projects", "name": "User Projects"},
            {"uri": "runtime://status", "name": "PASL Runtime Status"},
        ]

    async def run(self):
        """Main loop for stdio JSON-RPC transport"""
        # Claude Desktop sends requests via stdin as JSON-RPC
        # This is a simplified implementation of the MCP protocol
        while True:
            try:
                line = sys.stdin.readline()
                if not line:
                    break
                
                line = line.strip()
                if not line:
                    continue

                request = json.loads(line)
                method = request.get("method")
                params = request.get("params", {})
                req_id = request.get("id")

                # Log every single request received from Claude
                if self.runtime.event_bus:
                    req_id_str = str(req_id) if req_id is not None else None
                    self.runtime.event_bus.publish(Event(
                        event_type=EventType.REQUEST_RECEIVED,
                        request_id=req_id_str,
                        payload={"method": method, "params": params}
                    ))

                if method == "initialize":
                    response = {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {
                            "protocolVersion": "2024-11-05",
                            "capabilities": {
                                "tools": {},
                                "resources": {}
                            },
                            "serverInfo": {"name": "PASL-Server", "version": "0.1.0"}
                        }
                    }
                elif method == "tools/list":
                    response = {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {"tools": self.list_tools()}
                    }
                elif method == "tools/call":
                    tool_name = params.get("name")
                    tool_args = params.get("arguments", {})
                    res = self.call_tool(tool_name, tool_args, request_id=req_id)
                    response = {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {"content": [{"type": "text", "text": json.dumps(res)}]}
                    }
                elif method == "resources/list":
                    response = {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {"resources": self.list_resources()}
                    }
                elif method == "resources/read":
                    uri = params.get("uri")
                    res = self.read_resource(uri, request_id=req_id)
                    response = {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "result": {"content": [{"type": "text", "text": json.dumps(res)}]}
                    }
                else:
                    response = {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "error": {"code": -32601, "message": f"Method {method} not found"}
                    }

                sys.stdout.write(json.dumps(response) + "\n")
                sys.stdout.flush()
                
            except Exception as e:
                # Write errors to stderr so they don't corrupt the JSON-RPC stream
                print(f"MCP Server Error: {e}", file=sys.stderr)
                
                # IMPORTANT: Send a JSON-RPC error response so the client doesn't timeout
                try:
                    req_id = locals().get('req_id')
                    error_response = {
                        "jsonrpc": "2.0",
                        "id": req_id,
                        "error": {"code": -32603, "message": f"Internal error: {str(e)}"}
                    }
                    sys.stdout.write(json.dumps(error_response) + "\n")
                    sys.stdout.flush()
                except:
                    pass

                if self.runtime.event_bus:
                    try:
                        self.runtime.event_bus.publish(Event(
                            event_type=EventType.ERROR,
                            payload={"error": str(e)}
                        ))
                    except:
                        pass
