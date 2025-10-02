from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import json
import os
from dotenv import load_dotenv

from tools.tavily_tool import TavilyTool
from tools.wikipedia_tool import WikipediaTool
from tools.wolfram_tool import WolframTool
from tools.memory_tool import MemoryTool

load_dotenv()

app = FastAPI(title="MCP Server for ReAct Agent")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize tools
tools = {
    "tavily_search": TavilyTool(),
    "wikipedia_search": WikipediaTool(),
    "wolfram_alpha": WolframTool(),
    "memory": MemoryTool()
}

class ToolRequest(BaseModel):
    tool_name: str
    parameters: Dict[str, Any]
    session_id: Optional[str] = None

class ToolResponse(BaseModel):
    success: bool
    result: Any
    error: Optional[str] = None

@app.get("/")
async def root():
    return {"message": "MCP Server is running", "available_tools": list(tools.keys())}

@app.get("/tools")
async def list_tools():
    """List all available tools with their descriptions"""
    tool_list = []
    for name, tool in tools.items():
        tool_list.append({
            "name": name,
            "description": tool.description,
            "parameters": tool.parameters_schema
        })
    return {"tools": tool_list}

@app.post("/execute", response_model=ToolResponse)
async def execute_tool(request: ToolRequest):
    """Execute a specific tool with given parameters"""
    if request.tool_name not in tools:
        raise HTTPException(status_code=404, detail=f"Tool '{request.tool_name}' not found")

    try:
        tool = tools[request.tool_name]

        # Add session_id to parameters if the tool supports it
        if hasattr(tool, 'supports_session') and tool.supports_session:
            request.parameters['session_id'] = request.session_id

        result = await tool.execute(**request.parameters)
        return ToolResponse(success=True, result=result)
    except Exception as e:
        return ToolResponse(success=False, result=None, error=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
