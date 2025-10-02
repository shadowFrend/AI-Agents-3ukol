import json
import os
from typing import Dict, Any, List
from datetime import datetime

class MemoryTool:
    def __init__(self):
        self.memory_dir = "/app/memory"
        os.makedirs(self.memory_dir, exist_ok=True)
        self.description = "Store and retrieve conversation memory"
        self.supports_session = True
        self.parameters_schema = {
            "action": {"type": "string", "description": "Action to perform: 'store', 'retrieve', 'clear'", "required": True},
            "content": {"type": "string", "description": "Content to store (for 'store' action)"},
            "session_id": {"type": "string", "description": "Session identifier"}
        }

    async def execute(self, action: str, session_id: str = "default", content: str = None, **kwargs) -> Dict[str, Any]:
        memory_file = os.path.join(self.memory_dir, f"{session_id}.json")

        if action == "store":
            if not content:
                return {"error": "Content is required for store action"}

            # Load existing memory
            memories = []
            if os.path.exists(memory_file):
                with open(memory_file, 'r') as f:
                    memories = json.load(f)

            # Add new memory
            memories.append({
                "timestamp": datetime.now().isoformat(),
                "content": content
            })

            # Keep only last 50 memories
            memories = memories[-50:]

            # Save updated memory
            with open(memory_file, 'w') as f:
                json.dump(memories, f)

            return {"success": True, "message": "Memory stored"}

        elif action == "retrieve":
            if not os.path.exists(memory_file):
                return {"memories": []}

            with open(memory_file, 'r') as f:
                memories = json.load(f)

            return {"memories": memories}

        elif action == "clear":
            if os.path.exists(memory_file):
                os.remove(memory_file)
            return {"success": True, "message": "Memory cleared"}

        else:
            return {"error": f"Unknown action: {action}"}
