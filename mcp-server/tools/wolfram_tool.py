import os
import wolframalpha
from typing import Dict, Any

class WolframTool:
    def __init__(self):
        self.app_id = os.getenv("WOLFRAM_APP_ID")
        self.client = wolframalpha.Client(self.app_id) if self.app_id else None
        self.description = "Perform mathematical computations and answer factual questions using Wolfram Alpha"
        self.parameters_schema = {
            "query": {"type": "string", "description": "Mathematical expression or question", "required": True}
        }

    async def execute(self, query: str, **kwargs) -> Dict[str, Any]:
        if not self.client:
            return {"error": "Wolfram Alpha API key not configured"}

        try:
            res = self.client.query(query)

            results = []
            for pod in res.pods:
                for subpod in pod.subpods:
                    if subpod.text:
                        results.append({
                            "title": pod.title,
                            "text": subpod.text
                        })

            if results:
                return {"query": query, "results": results}
            else:
                return {"error": "No results found"}

        except Exception as e:
            return {"error": f"Wolfram Alpha error: {str(e)}"}
