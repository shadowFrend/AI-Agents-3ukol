import httpx
import os
from typing import Dict, Any

class MCPClient:
    def __init__(self):
        self.base_url = os.getenv("MCP_SERVER_URL", "http://localhost:8001")

    async def list_tools(self) -> Dict[str, Any]:
        """List available tools from MCP server"""
        async with httpx.AsyncClient() as client:
            response = await client.get(f"{self.base_url}/tools")
            return response.json()

    async def execute_tool(self, tool_name: str, parameters: Dict[str, Any], session_id: str = None) -> Dict[str, Any]:
        """Execute a tool via MCP server"""
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self.base_url}/execute",
                json={
                    "tool_name": tool_name,
                    "parameters": parameters,
                    "session_id": session_id
                }
            )

            if response.status_code == 200:
                result = response.json()
                if result["success"]:
                    return result["result"]
                else:
                    return {"error": result.get("error", "Unknown error")}
            else:
                return {"error": f"MCP server error: {response.status_code}"}
