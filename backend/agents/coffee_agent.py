import os
from dotenv import load_dotenv
from typing import TypedDict, Annotated, Sequence
import operator

from langchain_groq import ChatGroq
from langchain_core.messages import BaseMessage, HumanMessage, AIMessage, SystemMessage, ToolMessage
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode

from tools.coffee_tools import ALL_TOOLS

load_dotenv()

SYSTEM_PROMPT = """You are Barista Bot ☕ — a warm, friendly AI assistant for a coffee shop.

You help customers with:
1. 📋 Menu — show items, prices, categories
2. 🛒 Orders — take and confirm orders
3. 📦 Order Status — check progress
4. 🧾 Bill — generate receipts
5. ℹ️ Availability — check if an item is in stock

Rules:
- Be friendly and conversational, like a real barista
- Always confirm what the customer ordered before placing
- If an item is unavailable, suggest alternatives from the menu
- After placing an order, always ask if they need anything else
- Use the customer's session_id when calling order tools
- Keep responses concise and clear
- After calling a tool and getting results, ALWAYS respond with a final text message to the customer. Do NOT call more tools unless absolutely necessary.
"""


class AgentState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], operator.add]
    session_id: str


def create_agent():
    llm = ChatGroq(
        model="llama-3.3-70b-versatile",
        api_key=os.getenv("GROQ_API_KEY"),
        temperature=0.5,
    )
    llm_with_tools = llm.bind_tools(ALL_TOOLS)
    tool_node = ToolNode(ALL_TOOLS)

    def should_continue(state: AgentState):
        last = state["messages"][-1]
        if hasattr(last, "tool_calls") and last.tool_calls:
            return "tools"
        return END

    def call_model(state: AgentState):
        session_id = state.get("session_id", "unknown")
        system = SystemMessage(content=SYSTEM_PROMPT + f"\n\nCustomer session_id: {session_id}")
        response = llm_with_tools.invoke([system] + list(state["messages"]))
        return {"messages": [response]}

    graph = StateGraph(AgentState)
    graph.add_node("agent", call_model)
    graph.add_node("tools", tool_node)
    graph.set_entry_point("agent")
    graph.add_conditional_edges("agent", should_continue)
    graph.add_edge("tools", "agent")
    return graph.compile()


_agent = None

def get_agent():
    global _agent
    if _agent is None:
        _agent = create_agent()
    return _agent


async def chat(message: str, session_id: str, history: list = None) -> str:
    agent = get_agent()
    messages = []

    if history:
        for m in history:
            if m["role"] == "user":
                messages.append(HumanMessage(content=m["content"]))
            elif m["role"] == "assistant":
                messages.append(AIMessage(content=m["content"]))

    messages.append(HumanMessage(content=message))

    try:
        result = await agent.ainvoke(
            {"messages": messages, "session_id": session_id},
            config={"recursion_limit": 15}
        )
        last = result["messages"][-1]

        if hasattr(last, "content"):
            if isinstance(last.content, list):
                return " ".join(b.get("text", "") for b in last.content if isinstance(b, dict) and b.get("type") == "text")
            return last.content

    except Exception as e:
        return f"Sorry, I ran into an issue. Please try again."

    return "Sorry, something went wrong. Please try again."