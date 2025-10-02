from fastapi import FastAPI, Request
from fastapi.responses import StreamingResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from sse_starlette.sse import EventSourceResponse
import json
import asyncio
from datetime import datetime
from typing import AsyncGenerator

from agent import ReActAgent

app = FastAPI()

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Initialize agent
agent = ReActAgent()

@app.get("/")
async def read_root():
    with open("static/index.html", "r") as f:
        return HTMLResponse(content=f.read())

async def message_generator(message: str, session_id: str) -> AsyncGenerator:
    """Generate SSE events for streaming response"""
    try:
        # Send initial acknowledgment
        yield {
            "event": "start",
            "data": json.dumps({
                "timestamp": datetime.now().isoformat(),
                "message": "Processing your request..."
            })
        }

        # Process through agent
        async for chunk in agent.process_stream(message, session_id):
            yield {
                "event": "message",
                "data": json.dumps({
                    "timestamp": datetime.now().isoformat(),
                    "content": chunk
                })
            }

        # Send completion event
        yield {
            "event": "complete",
            "data": json.dumps({
                "timestamp": datetime.now().isoformat()
            })
        }

    except Exception as e:
        yield {
            "event": "error",
            "data": json.dumps({
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            })
        }

@app.get("/chat")
async def chat_endpoint(message: str, session_id: str = "default"):
    return EventSourceResponse(message_generator(message, session_id))

@app.post("/new-session")
async def new_session():
    """Create a new chat session"""
    session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    # Clear memory for new session
    await agent.clear_memory(session_id)

    return {"session_id": session_id}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
