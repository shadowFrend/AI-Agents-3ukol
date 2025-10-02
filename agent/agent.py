import os
import httpx
import json
import asyncio
from typing import Dict, Any, AsyncGenerator, List
from datetime import datetime
from langchain.schema import HumanMessage, AIMessage, SystemMessage
from langchain.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolExecutor
from typing_extensions import TypedDict
from dotenv import load_dotenv

from mcp_client import MCPClient

load_dotenv()

class AgentState(TypedDict):
    """State for the ReAct agent"""
    messages: List[Any]
    current_thought: str
    current_action: str
    current_observation: str
    final_answer: str
    iteration: int
    max_iterations: int

class ReActAgent:
    def __init__(self):
        self.ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
        self.model_name = os.getenv("MODEL_NAME", "mistral")
        self.mcp_client = MCPClient()
        self.temperature = float(os.getenv("TEMPERATURE", 0.7))
        self._model_ensured = False

        # Build the graph
        self.graph = self._build_graph()

    async def _ensure_model(self):
        """Ensure the Mistral model is available"""
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                # Check if model exists
                response = await client.post(
                    f"{self.ollama_url}/api/show",
                    json={"name": self.model_name}
                )
                if response.status_code != 200:
                    # Pull the model
                    await client.post(
                        f"{self.ollama_url}/api/pull",
                        json={"name": self.model_name}
                    )
            except Exception as e:
                print(f"Error ensuring model: {e}")

    def _build_graph(self) -> StateGraph:
        """Build the LangGraph workflow"""
        workflow = StateGraph(AgentState)

        # Add nodes
        workflow.add_node("think", self.think_step)
        workflow.add_node("act", self.act_step)
        workflow.add_node("observe", self.observe_step)
        workflow.add_node("answer", self.answer_step)

        # Add edges
        workflow.add_edge("think", "act")
        workflow.add_edge("act", "observe")

        # Conditional edges
        workflow.add_conditional_edges(
            "observe",
            self.should_continue,
            {
                "continue": "think",
                "answer": "answer"
            }
        )

        workflow.add_edge("answer", END)

        # Set entry point
        workflow.set_entry_point("think")

        return workflow.compile()

    async def think_step(self, state: AgentState) -> AgentState:
        """Generate a thought about the current situation"""
        query = state['messages'][-1] if state.get('messages') else ""

        # For simple questions, just provide direct answer
        prompt = f"""You are a helpful assistant. Answer the following question concisely:

Question: {query}

Answer:"""

        response = await self._call_ollama(prompt)
        return {**state, "current_thought": response}

    async def act_step(self, state: AgentState) -> AgentState:
        """Decide on an action based on the thought"""
        # Directly provide answer from thought
        return {**state, "current_action": f"ANSWER: {state.get('current_thought', '')}"}

    async def observe_step(self, state: AgentState) -> AgentState:
        """Execute the action and observe the result"""
        action = state.get('current_action', '').strip()
        current_observation = state.get('current_observation', '')
        final_answer = state.get('final_answer', '')
        iteration = state.get('iteration', 0)

        if action.startswith("TOOL:"):
            # Parse tool call
            try:
                parts = action.split("|")
                tool_name = parts[0].replace("TOOL:", "").strip()
                params_str = parts[1].replace("PARAMS:", "").strip() if len(parts) > 1 else "{}"
                params = json.loads(params_str)

                # Execute tool via MCP
                result = await self.mcp_client.execute_tool(tool_name, params)
                current_observation = json.dumps(result, indent=2)
            except Exception as e:
                current_observation = f"Error executing tool: {str(e)}"

        elif action.startswith("ANSWER:"):
            final_answer = action.replace("ANSWER:", "").strip()

        iteration += 1
        return {**state, "current_observation": current_observation, "final_answer": final_answer, "iteration": iteration}

    def should_continue(self, state: AgentState) -> str:
        """Decide whether to continue or provide final answer"""
        if state.get('final_answer'):
            return "answer"
        if state.get('iteration', 0) >= state.get('max_iterations', 10):
            return "answer"
        return "continue"

    async def answer_step(self, state: AgentState) -> AgentState:
        """Provide the final answer"""
        final_answer = state.get('final_answer', '')

        if not final_answer:
            # Synthesize answer from observations
            prompt = f"""Based on all the information gathered:

Observations: {state.get('current_observation', '')}

Provide a comprehensive answer to the user's original query: {state.get('messages', [''])[-1]}"""

            final_answer = await self._call_ollama(prompt)

        return {**state, "final_answer": final_answer}

    async def _call_ollama(self, prompt: str) -> str:
        """Call Ollama API"""
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.model_name,
                    "prompt": prompt,
                    "temperature": self.temperature,
                    "stream": False
                }
            )

            if response.status_code == 200:
                return response.json()["response"]
            else:
                raise Exception(f"Ollama API error: {response.status_code}")

    async def process_stream(self, message: str, session_id: str) -> AsyncGenerator:
        """Process a message and stream the response"""
        # Ensure model is available
        if not self._model_ensured:
            await self._ensure_model()
            self._model_ensured = True

        # Initialize state
        state: AgentState = {
            "messages": [message],
            "current_thought": "",
            "current_action": "",
            "current_observation": "",
            "final_answer": "",
            "iteration": 0,
            "max_iterations": int(os.getenv("MAX_ITERATIONS", 10))
        }

        # Store in memory
        await self.mcp_client.execute_tool("memory", {
            "action": "store",
            "content": f"User: {message}",
            "session_id": session_id
        })

        # Retrieve previous memories
        memories = await self.mcp_client.execute_tool("memory", {
            "action": "retrieve",
            "session_id": session_id
        })

        # Process through graph
        yield "🤔 Thinking...\n"

        config = {"recursion_limit": 50}
        async for event in self.graph.astream(state, config=config):
            if "think" in event:
                yield f"💭 Thought: {event['think'].get('current_thought', '')[:100]}...\n"
            elif "act" in event:
                yield f"🎯 Action: {event['act'].get('current_action', '')[:100]}...\n"
            elif "observe" in event:
                yield f"👀 Observation received\n"
            elif "answer" in event:
                yield f"\n✅ Final Answer:\n{event['answer'].get('final_answer', '')}"
                state = event['answer']

        # Store assistant response in memory
        await self.mcp_client.execute_tool("memory", {
            "action": "store",
            "content": f"Assistant: {state.get('final_answer', '')}",
            "session_id": session_id
        })

    async def clear_memory(self, session_id: str):
        """Clear memory for a session"""
        await self.mcp_client.execute_tool("memory", {
            "action": "clear",
            "session_id": session_id
        })
