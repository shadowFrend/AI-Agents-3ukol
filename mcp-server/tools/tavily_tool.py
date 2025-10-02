import os
import httpx
from typing import Dict, Any

class TavilyTool:
    def __init__(self):
        self.api_key = os.getenv("TAVILY_API_KEY")
        self.description = "Search the web for current information using Tavily"
        self.parameters_schema = {
            "query": {"type": "string", "description": "Search query", "required": True},
            "max_results": {"type": "integer", "description": "Maximum number of results", "default": 5}
        }

    async def execute(self, query: str, max_results: int = 5, **kwargs) -> Dict[str, Any]:
        if not self.api_key:
            return {"error": "Tavily API key not configured"}

        async with httpx.AsyncClient() as client:
            response = await client.post(
                "https://api.tavily.com/search",
                json={
                    "api_key": self.api_key,
                    "query": query,
                    "max_results": max_results
                }
            )

            if response.status_code == 200:
                return response.json()
            else:
                return {"error": f"Tavily API error: {response.status_code}"}
