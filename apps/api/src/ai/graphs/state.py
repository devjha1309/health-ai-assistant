from __future__ import annotations

from typing import Annotated, Any, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages

from src.ai.rag.attribution import Citation
from src.ai.rag.types import RetrievedChunk


class HealthCoachState(TypedDict, total=False):
    messages: Annotated[list[BaseMessage], add_messages]
    user_id: str
    conversation_id: str
    query: str
    retrieved_chunks: list[RetrievedChunk]
    memories: list[str]
    citations: list[Citation]
    tool_results: list[dict[str, Any]]
    final_answer: str
    should_execute_tools: bool
