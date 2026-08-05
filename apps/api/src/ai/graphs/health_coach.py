from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Any, Literal
from uuid import UUID

import structlog
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph
from langgraph.prebuilt import ToolNode

from src.ai.graphs.state import HealthCoachState
from src.ai.memory.conversation_memory import ConversationMemory
from src.ai.memory.long_term_memory import LongTermMemoryService
from src.ai.memory.summary_memory import SummaryMemoryService
from src.ai.rag.attribution import CitationFormatter, format_answer_with_citations
from src.ai.rag.pipeline import RAGPipeline
from src.ai.tools.deps import ToolDependencies
from src.ai.tools.diet_tools import create_diet_tools
from src.ai.tools.goal_tools import create_goal_tools
from src.ai.tools.meal_tools import create_meal_tools
from src.ai.tools.report_tools import create_report_tools
from src.ai.tools.tracking_tools import create_tracking_tools
from src.ai.tools.workout_tools import create_workout_tools
from src.config.settings import Settings, settings
from src.domain.interfaces.llm_provider import LLMProvider
from src.infrastructure.ai.llm_factory import build_chat_model, llm_is_configured
from src.infrastructure.repositories.memory_repository import MemoryRepository

logger = structlog.get_logger(__name__)


class _NoOpMemoryRepository:
    async def create(self, **kwargs: Any) -> Any:
        from datetime import UTC, datetime
        from uuid import uuid4

        from src.infrastructure.repositories.memory_repository import MemoryRecord

        return MemoryRecord(
            id=uuid4(),
            user_id=kwargs["user_id"],
            content=kwargs["content"],
            category=kwargs.get("category", "fact"),
            metadata=kwargs.get("metadata") or {},
            created_at=datetime.now(UTC),
        )

    async def search(self, **kwargs: Any) -> list[Any]:
        return []

    async def list_recent(self, **kwargs: Any) -> list[Any]:
        return []


class HealthCoachGraph:
    """LangGraph orchestration for the health coaching assistant."""

    def __init__(
        self,
        *,
        llm_provider: LLMProvider | None = None,
        app_settings: Settings | None = None,
        tool_deps: ToolDependencies | None = None,
        memory_repository: MemoryRepository | None = None,
        rag_pipeline: RAGPipeline | None = None,
        conversation_memory: ConversationMemory | None = None,
        checkpointer: BaseCheckpointSaver | None = None,
    ) -> None:
        self._settings = app_settings or settings
        self._llm_provider = llm_provider
        self._tool_deps = tool_deps
        self._memory_repository = memory_repository or _NoOpMemoryRepository()
        self._rag = rag_pipeline
        self._conversation_memory = conversation_memory or ConversationMemory()
        self._long_term_memory = LongTermMemoryService(self._memory_repository, llm_provider=llm_provider)
        self._summary_memory = SummaryMemoryService(conversation_memory=self._conversation_memory)
        self._checkpointer = checkpointer or MemorySaver()
        self._tools = self._build_tools() if self._tool_deps else []
        self._llm = build_chat_model(self._settings, temperature=0.2)
        if self._tools:
            self._llm = self._llm.bind_tools(self._tools)
        self._answer_llm = build_chat_model(self._settings, temperature=0.2)
        self._graph = self._compile_graph()

    @property
    def graph(self):
        return self._graph

    def _build_tools(self):
        deps = self._tool_deps
        if deps is None:
            return []
        return (
            create_meal_tools(deps)
            + create_tracking_tools(deps)
            + create_workout_tools(deps)
            + create_diet_tools(deps)
            + create_goal_tools(deps)
            + create_report_tools(deps)
        )

    def _compile_graph(self):
        graph = StateGraph(HealthCoachState)
        graph.add_node("load_memory", self._load_memory)
        graph.add_node("retrieve", self._retrieve)
        graph.add_node("agent_reason", self._agent_reason)
        if self._tools:
            graph.add_node("execute_tools", ToolNode(self._tools))
        graph.add_node("generate_answer", self._generate_answer)
        graph.add_node("persist_memory", self._persist_memory)

        graph.set_entry_point("load_memory")
        graph.add_edge("load_memory", "retrieve")
        graph.add_edge("retrieve", "agent_reason")
        if self._tools:
            graph.add_conditional_edges(
                "agent_reason",
                self._route_after_reasoning,
                {
                    "execute_tools": "execute_tools",
                    "generate_answer": "generate_answer",
                },
            )
            graph.add_edge("execute_tools", "generate_answer")
        else:
            graph.add_edge("agent_reason", "generate_answer")
        graph.add_edge("generate_answer", "persist_memory")
        graph.add_edge("persist_memory", END)

        return graph.compile(checkpointer=self._checkpointer)

    async def stream(
        self,
        *,
        message: str,
        user_id: str,
        history: list[dict[str, str]] | None = None,
        memories: list[str] | None = None,
        conversation_id: str = "default",
    ) -> AsyncIterator[str]:
        if not llm_is_configured(self._settings):
            yield (
                "No LLM API key is configured. Add GROQ_API_KEY (or OPENAI_API_KEY) to `.env`, "
                "restart the API, then ask again."
            )
            return

        if self._llm_provider is not None:
            try:
                chunks = await self._rag.retrieve(message) if self._rag is not None else []
            except Exception:  # noqa: BLE001
                chunks = []
            context = CitationFormatter(chunks).context_block() if chunks else "No retrieved knowledge."
            memory_block = "\n".join(memories or [])
            history_block = "\n".join(
                f"{item['role']}: {item['content']}" for item in (history or [])[-8:]
            )
            prompt = (
                f"Conversation history:\n{history_block}\n\n"
                f"User memories:\n{memory_block}\n\n"
                f"User message: {message}"
            )
            async for chunk in self._llm_provider.stream(
                prompt=prompt,
                system=(
                    "You are a health AI coach. Ground factual claims in retrieved knowledge and "
                    "include inline citations like [1], [2] when sources exist.\n\n"
                    f"Retrieved knowledge:\n{context}"
                ),
                temperature=0.2,
            ):
                yield chunk
            return

        result = await self.ainvoke(
            user_id=user_id,
            conversation_id=conversation_id,
            message=message,
        )
        final_answer = result.get("final_answer", "")
        if final_answer:
            yield final_answer

    async def _load_memory(self, state: HealthCoachState) -> dict[str, Any]:
        user_id = state.get("user_id")
        conversation_id = state.get("conversation_id", "default")
        if not user_id:
            return {"memories": []}

        query = state.get("query") or self._latest_user_message(state)
        memory_context = await self._long_term_memory.format_context(
            user_id=UUID(user_id),
            query=query,
        )
        summary = await self._summary_memory.maybe_summarize(
            user_id=user_id,
            conversation_id=conversation_id,
        )
        memories: list[str] = list(state.get("memories", []))
        if summary:
            memories.append(f"Conversation summary: {summary}")
        if memory_context:
            memories.append(memory_context)
        return {"memories": memories}

    async def _retrieve(self, state: HealthCoachState) -> dict[str, Any]:
        query = state.get("query") or self._latest_user_message(state)
        if self._rag is None:
            return {"query": query, "retrieved_chunks": [], "citations": []}

        chunks = await self._rag.retrieve(query)
        formatter = CitationFormatter(chunks)
        return {
            "query": query,
            "retrieved_chunks": chunks,
            "citations": formatter.citations,
        }

    async def _agent_reason(self, state: HealthCoachState) -> dict[str, Any]:
        messages = list(state.get("messages", []))
        context = self._build_context(state)
        system = SystemMessage(
            content=(
                "You are a health AI coach. Use tools when the user requests logging, plans, "
                "or reports. For factual nutrition/health claims, rely on retrieved knowledge."
                f"\n\n{context}"
            )
        )
        response = await self._llm.ainvoke([system, *messages])
        tool_calls = getattr(response, "tool_calls", None) or []
        return {
            "messages": [response],
            "should_execute_tools": bool(tool_calls),
            "tool_results": state.get("tool_results", []),
        }

    async def _generate_answer(self, state: HealthCoachState) -> dict[str, Any]:
        chunks = state.get("retrieved_chunks", [])
        formatter = CitationFormatter(chunks)
        memories = "\n".join(state.get("memories", []))
        tool_results = self._extract_tool_results(state)
        query = state.get("query") or self._latest_user_message(state)

        system = SystemMessage(
            content=(
                "Generate the final user-facing answer. Every factual health or nutrition claim "
                "must include inline citations like [1], [2] mapped to retrieved sources. "
                "If no retrieved context supports a claim, say you are unsure."
                f"\n\nRetrieved context:\n{formatter.context_block()}"
                f"\n\nMemories:\n{memories}"
                f"\n\nTool results:\n{tool_results}"
            )
        )
        response = await self._answer_llm.ainvoke([system, HumanMessage(content=query)])
        bundle = format_answer_with_citations(str(response.content), chunks)
        return {
            "final_answer": bundle.answer,
            "citations": bundle.citations,
            "messages": [AIMessage(content=bundle.answer)],
        }

    async def _persist_memory(self, state: HealthCoachState) -> dict[str, Any]:
        user_id = state.get("user_id")
        conversation_id = state.get("conversation_id", "default")
        if not user_id:
            return {}

        final_answer = state.get("final_answer", "")
        query = state.get("query") or self._latest_user_message(state)

        await self._conversation_memory.add_message(
            user_id=user_id,
            conversation_id=conversation_id,
            role="user",
            content=query,
        )
        if final_answer:
            await self._conversation_memory.add_message(
                user_id=user_id,
                conversation_id=conversation_id,
                role="assistant",
                content=final_answer,
            )
            await self._long_term_memory.extract_and_store(
                user_id=UUID(user_id),
                conversation_text=f"User: {query}\nAssistant: {final_answer}",
            )
        return {}

    @staticmethod
    def _route_after_reasoning(state: HealthCoachState) -> Literal["execute_tools", "generate_answer"]:
        if state.get("should_execute_tools"):
            return "execute_tools"
        return "generate_answer"

    @staticmethod
    def _latest_user_message(state: HealthCoachState) -> str:
        for message in reversed(state.get("messages", [])):
            if isinstance(message, HumanMessage):
                return str(message.content)
            if getattr(message, "type", "") == "human":
                return str(message.content)
        return ""

    @staticmethod
    def _extract_tool_results(state: HealthCoachState) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        for message in state.get("messages", []):
            if isinstance(message, ToolMessage):
                results.append(
                    {
                        "tool_call_id": message.tool_call_id,
                        "content": message.content,
                    }
                )
        return results

    @staticmethod
    def _build_context(state: HealthCoachState) -> str:
        chunks = state.get("retrieved_chunks", [])
        if not chunks:
            return "No retrieved knowledge available."
        formatter = CitationFormatter(chunks)
        return formatter.context_block()

    async def ainvoke(
        self,
        *,
        user_id: str,
        conversation_id: str,
        message: str,
        thread_id: str | None = None,
    ) -> HealthCoachState:
        config = {"configurable": {"thread_id": thread_id or conversation_id}}
        initial_state: HealthCoachState = {
            "messages": [HumanMessage(content=message)],
            "user_id": user_id,
            "conversation_id": conversation_id,
            "query": message,
            "tool_results": [],
        }
        return await self._graph.ainvoke(initial_state, config=config)


def build_health_coach_graph(
    *,
    llm_provider: LLMProvider | None = None,
    app_settings: Settings | None = None,
    tool_deps: ToolDependencies | None = None,
    memory_repository: MemoryRepository | None = None,
    rag_pipeline: RAGPipeline | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
) -> Any:
    return HealthCoachGraph(
        llm_provider=llm_provider,
        app_settings=app_settings,
        tool_deps=tool_deps,
        memory_repository=memory_repository,
        rag_pipeline=rag_pipeline,
        checkpointer=checkpointer,
    ).graph
