"""Educational agent: service health data is synthetic."""
import logging
import os
from functools import lru_cache
from typing import Annotated, Literal, TypedDict

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_nvidia_ai_endpoints import ChatNVIDIA
from langgraph.errors import GraphRecursionError
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition

logger = logging.getLogger("uvicorn.error")
app = FastAPI(title="LangGraph + NVIDIA NIM Agent on OKE")


@tool
def check_service_health(environment: Literal["production", "staging"]) -> str:
    """Return synthetic lab service health for production or staging."""
    logger.info("Synthetic service-health tool executed")
    return {
        "production": "SIMULATED: OKE active; Load Balancer healthy; database online.",
        "staging": "SIMULATED: OKE active; average latency 14ms; cache online.",
    }[environment]


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]


@lru_cache(maxsize=1)
def get_graph():
    options = {"model": os.environ["NVIDIA_MODEL"], "temperature": 0, "max_tokens": 512}
    if os.getenv("NVIDIA_BASE_URL"):
        options["base_url"] = os.environ["NVIDIA_BASE_URL"]
    llm = ChatNVIDIA(**options).bind_tools([check_service_health])

    def agent(state: AgentState):
        return {"messages": [llm.invoke(state["messages"])]}

    workflow = StateGraph(AgentState)
    workflow.add_node("agent", agent)
    workflow.add_node("tools", ToolNode([check_service_health]))
    workflow.add_edge(START, "agent")
    workflow.add_conditional_edges("agent", tools_condition)
    workflow.add_edge("tools", "agent")
    return workflow.compile()


class QueryRequest(BaseModel):
    question: str = Field(min_length=1, max_length=4000)


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.post("/invoke")
def invoke(req: QueryRequest):
    if not os.getenv("NVIDIA_MODEL"):
        raise HTTPException(status_code=503, detail="Model configuration is missing")
    if not os.getenv("NVIDIA_API_KEY") and not os.getenv("NVIDIA_BASE_URL"):
        raise HTTPException(status_code=503, detail="Inference configuration is missing")
    try:
        result = get_graph().invoke(
            {"messages": [
                SystemMessage(content="You are a lab assistant. Use check_service_health for service status. Always explain that its results are simulated."),
                HumanMessage(content=req.question),
            ]},
            config={"recursion_limit": 8},
        )
    except GraphRecursionError:
        raise HTTPException(status_code=502, detail="Agent iteration limit reached") from None
    except Exception:
        # Provider exceptions can contain request data; do not log their contents.
        logger.warning("Inference request failed")
        raise HTTPException(status_code=502, detail="Inference request failed") from None
    return {"answer": result["messages"][-1].content, "simulated_tool_data": True}
