# ReAct Agent with MCP Server and LangGraph

A sophisticated AI agent implementation using the ReAct (Reasoning and Acting) pattern, powered by Mistral LLM via Ollama, with Model Context Protocol (MCP) server architecture and LangGraph for workflow orchestration.

## Architecture

This project implements a multi-component architecture:

- **Agent Service**: FastAPI-based service running the ReAct agent with LangGraph workflow
- **MCP Server**: Centralized tool server implementing the Model Context Protocol
- **Ollama**: Local LLM inference server running Mistral
- **Web Interface**: Interactive chat UI with real-time streaming

## Features

- **ReAct Pattern**: Think-Act-Observe loop for structured reasoning
- **Multiple Tools**:
  - 🔍 **Tavily Search**: Web search for current information
  - 📚 **Wikipedia**: Access to factual knowledge
  - 🔢 **Wolfram Alpha**: Mathematical computations
  - 🧠 **Memory**: Conversation history management
- **Real-time Streaming**: Server-Sent Events (SSE) for live response updates
- **Session Management**: Multi-session support with isolated memory
- **Modern UI**: Dark-themed responsive interface

## Prerequisites

- Docker and Docker Compose
- At least 8GB RAM (for Ollama and Mistral model)
- (Optional) API keys for external services:
  - Tavily API key
  - Wolfram Alpha App ID

## Installation

1. Clone the repository:
```bash
git clone <repository-url>
cd react-agent-mcp
```

2. Create environment file:
```bash
cp .env.example .env
```

3. Edit `.env` and add your API keys (optional but recommended):
```env
TAVILY_API_KEY=your_tavily_api_key_here
WOLFRAM_APP_ID=your_wolfram_app_id_here
```

4. Start the services:
```bash
docker-compose up -d
```

This will:
- Pull the Ollama image and download the Mistral model (first run may take several minutes)
- Build and start the MCP server
- Build and start the agent service
- Set up networking between all services

## Usage

1. Open your browser and navigate to:
```
http://localhost:8000
```

2. Start chatting with the agent! Try questions like:
   - "What's the weather in Paris today?"
   - "Calculate the derivative of x^2 + 3x + 5"
   - "Tell me about quantum computing"
   - "What is 157 * 234?"

3. The agent will:
   - Think about your question
   - Decide which tool to use
   - Execute the tool via MCP server
   - Observe the results
   - Provide a comprehensive answer

## Project Structure

```
react-agent-mcp/
├── docker-compose.yml          # Docker Compose configuration
├── .env.example                # Environment variables template
├── agent/                      # ReAct Agent service
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── main.py                 # FastAPI application
│   ├── agent.py                # ReAct agent with LangGraph
│   ├── mcp_client.py           # MCP client
│   └── static/                 # Web UI files
│       ├── index.html
│       ├── style.css
│       └── script.js
├── mcp-server/                 # MCP Tool Server
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── server.py               # FastAPI MCP server
│   └── tools/                  # Tool implementations
│       ├── __init__.py
│       ├── tavily_tool.py      # Web search
│       ├── wikipedia_tool.py   # Wikipedia search
│       ├── wolfram_tool.py     # Wolfram Alpha
│       └── memory_tool.py      # Conversation memory
└── README.md
```

## API Endpoints

### Agent Service (Port 8000)

- `GET /` - Web interface
- `POST /chat` - Send a message (returns SSE stream)
- `POST /new-session` - Create a new chat session

### MCP Server (Port 8001)

- `GET /` - Server status
- `GET /tools` - List available tools
- `POST /execute` - Execute a tool

## Configuration

Environment variables in `.env`:

| Variable | Description | Default |
|----------|-------------|---------|
| `TAVILY_API_KEY` | Tavily API key for web search | - |
| `WOLFRAM_APP_ID` | Wolfram Alpha App ID | - |
| `OLLAMA_URL` | Ollama service URL | `http://ollama:11434` |
| `MCP_SERVER_URL` | MCP server URL | `http://mcp-server:8001` |
| `MODEL_NAME` | Ollama model to use | `mistral` |
| `TEMPERATURE` | LLM temperature | `0.7` |
| `MAX_ITERATIONS` | Max ReAct iterations | `10` |

## Development

### Running Individual Services

**MCP Server:**
```bash
cd mcp-server
pip install -r requirements.txt
python server.py
```

**Agent Service:**
```bash
cd agent
pip install -r requirements.txt
python main.py
```

### Adding New Tools

1. Create a new tool in `mcp-server/tools/`:
```python
class MyTool:
    def __init__(self):
        self.description = "Tool description"
        self.parameters_schema = {
            "param": {"type": "string", "required": True}
        }

    async def execute(self, param: str, **kwargs):
        # Tool implementation
        return {"result": "..."}
```

2. Register the tool in `mcp-server/server.py`:
```python
from tools.my_tool import MyTool

tools = {
    # ... existing tools
    "my_tool": MyTool()
}
```

## Troubleshooting

### Ollama Model Not Found

If you see errors about the model not being found, manually pull it:
```bash
docker-compose exec ollama ollama pull mistral
```

### Memory Issues

If containers are killed due to OOM:
- Increase Docker memory limit to at least 8GB
- Use a smaller model like `mistral:7b-instruct`

### Port Conflicts

If ports 8000, 8001, or 11434 are already in use, modify them in `docker-compose.yml`

### API Tool Errors

- Tavily and Wolfram Alpha tools require API keys
- Without keys, these tools will return errors
- Wikipedia tool works without API key

## License

MIT

## Acknowledgments

- Built with [LangGraph](https://github.com/langchain-ai/langgraph)
- Uses [Ollama](https://ollama.ai/) for local LLM inference
- Powered by [Mistral](https://mistral.ai/) model
- Implements Model Context Protocol (MCP) architecture
