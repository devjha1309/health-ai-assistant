from collections.abc import AsyncIterator
from datetime import datetime, timezone
from uuid import UUID, uuid4

from src.application.dto.chat_dto import ChatMessageDTO, CreateConversationDTO
from src.application.use_cases.meal_use_cases import MealUseCases
from src.core.exceptions import NotFoundError
from src.domain.entities.conversation import Conversation, Message
from src.domain.interfaces.conversation_repository import ConversationRepository
from src.domain.interfaces.llm_provider import LLMProvider


class ChatUseCases:
    def __init__(
        self,
        conversation_repo: ConversationRepository,
        health_coach_graph: object | None = None,
        meal_use_cases: MealUseCases | None = None,
        llm_provider: LLMProvider | None = None,
    ) -> None:
        self._conversation_repo = conversation_repo
        self._health_coach_graph = health_coach_graph
        self._meal_use_cases = meal_use_cases
        self._llm_provider = llm_provider

    async def list_conversations(self, user_id: UUID) -> list[Conversation]:
        return await self._conversation_repo.list_by_user(user_id)

    async def create_conversation(
        self, user_id: UUID, dto: CreateConversationDTO
    ) -> Conversation:
        now = datetime.now(timezone.utc)
        conversation = Conversation(
            id=uuid4(),
            user_id=user_id,
            title=dto.title,
            context_type=dto.context_type,
            is_active=True,
            created_at=now,
            updated_at=now,
        )
        return await self._conversation_repo.create(conversation)

    async def get_conversation(self, conversation_id: UUID, user_id: UUID) -> Conversation:
        conversation = await self._conversation_repo.get_by_id(conversation_id)
        if not conversation or conversation.user_id != user_id:
            raise NotFoundError("Conversation", str(conversation_id))
        return conversation

    async def get_messages(self, conversation_id: UUID, user_id: UUID) -> list[Message]:
        await self.get_conversation(conversation_id, user_id)
        return await self._conversation_repo.get_messages(conversation_id)

    async def _resolve_conversation_id(
        self,
        user_id: UUID,
        conversation_id: str | None,
        context_type: str = "general",
    ) -> UUID:
        if conversation_id:
            resolved = UUID(conversation_id)
            await self.get_conversation(resolved, user_id)
            return resolved
        conversation = await self.create_conversation(
            user_id,
            CreateConversationDTO(context_type=context_type),
        )
        return conversation.id

    async def stream_chat(
        self, user_id: UUID, dto: ChatMessageDTO
    ) -> AsyncIterator[str]:
        now = datetime.now(timezone.utc)
        conversation_id = await self._resolve_conversation_id(
            user_id, dto.conversation_id, dto.context_type
        )

        user_message = Message(
            id=uuid4(),
            conversation_id=conversation_id,
            role="user",
            content=dto.message,
            created_at=now,
        )
        await self._conversation_repo.add_message(user_message)

        memories = await self._conversation_repo.get_memories(user_id)
        history = await self._conversation_repo.get_messages(conversation_id)

        full_response = ""
        try:
            if self._health_coach_graph is None:
                full_response = (
                    "AI coach is not configured. Set GROQ_API_KEY (or OPENAI_API_KEY) "
                    "in the API environment, restart the API, then try again."
                )
                yield full_response
            else:
                stream = self._health_coach_graph.stream(
                    message=dto.message,
                    user_id=str(user_id),
                    history=[{"role": m.role, "content": m.content} for m in history],
                    memories=[
                        item["content"] if isinstance(item, dict) else str(item)
                        for item in memories
                    ],
                    conversation_id=str(conversation_id),
                )
                if hasattr(stream, "__aiter__"):
                    async for chunk in stream:
                        text = str(chunk)
                        full_response += text
                        yield text
                else:
                    for chunk in stream:
                        text = str(chunk)
                        full_response += text
                        yield text
        except Exception as exc:  # noqa: BLE001 - surface coach failures to the client
            full_response = (
                "I couldn't complete that answer right now. "
                f"({exc.__class__.__name__}: {exc}). "
                "If this mentions an API key, add GROQ_API_KEY to `.env` and restart the API."
            )
            yield full_response

        await self._save_assistant_message(conversation_id, full_response)

    async def stream_meal_image(
        self,
        user_id: UUID,
        *,
        image_bytes: bytes,
        content_type: str,
        conversation_id: str | None = None,
        hint: str | None = None,
    ) -> AsyncIterator[str]:
        if self._meal_use_cases is None:
            yield "Meal image analysis is not available right now."
            return

        now = datetime.now(timezone.utc)
        resolved_id = await self._resolve_conversation_id(user_id, conversation_id)
        user_text = "📷 Shared a meal photo"
        if hint and hint.strip():
            user_text = f"📷 Shared a meal photo\n{hint.strip()}"

        await self._conversation_repo.add_message(
            Message(
                id=uuid4(),
                conversation_id=resolved_id,
                role="user",
                content=user_text,
                metadata={"has_image": True, "content_type": content_type},
                created_at=now,
            )
        )

        yield "Analyzing your meal photo...\n\n"

        try:
            recognition = await self._meal_use_cases.recognize_from_image(
                image_bytes=image_bytes,
                content_type=content_type,
                hint=hint,
            )
        except Exception as exc:  # noqa: BLE001
            msg = str(exc)
            if "rate_limit" in msg.lower() or "429" in msg:
                error = (
                    "I'm temporarily rate-limited analyzing photos. "
                    "Please wait about 15 seconds and send the image again."
                )
            else:
                error = (
                    "I couldn't analyze that meal photo. "
                    f"({exc.__class__.__name__}: {exc}). "
                    "Try a clearer, well-lit photo of the plate."
                )
            yield error
            await self._save_assistant_message(resolved_id, f"Analyzing your meal photo...\n\n{error}")
            return

        detail_block = self._format_meal_recognition(recognition)
        coach_reply = await self._coach_commentary_for_meal(recognition, hint=hint)
        full_response = f"Analyzing your meal photo...\n\n{detail_block}"
        if coach_reply:
            full_response = f"{full_response}\n\n{coach_reply}"

        # Stream remaining content after the progress line already yielded.
        remainder = f"{detail_block}"
        if coach_reply:
            remainder = f"{remainder}\n\n{coach_reply}"
        # Yield in small chunks for a streaming feel.
        step = 80
        for i in range(0, len(remainder), step):
            yield remainder[i : i + step]

        await self._save_assistant_message(resolved_id, full_response)

    def _format_meal_recognition(self, recognition: dict) -> str:
        items = recognition.get("_raw_items") or []
        item_lines: list[str] = []
        if items:
            for idx, item in enumerate(items, start=1):
                item_lines.append(
                    f"{idx}. {item.get('name', 'Food')} — "
                    f"{float(item.get('calories', 0) or 0):.0f} kcal · "
                    f"P {float(item.get('protein_g', 0) or 0):.1f}g · "
                    f"C {float(item.get('carbs_g', 0) or 0):.1f}g · "
                    f"F {float(item.get('fat_g', 0) or 0):.1f}g"
                )
        else:
            for idx, name in enumerate(recognition.get("items") or [], start=1):
                item_lines.append(f"{idx}. {name}")

        confidence = float(recognition.get("confidence", 0) or 0) * 100
        notes = recognition.get("notes")
        lines = [
            f"**{recognition.get('name', 'Recognized meal')}**",
            "",
            "**Estimated totals**",
            (
                f"- Calories: {float(recognition.get('calories', 0) or 0):.0f} kcal\n"
                f"- Protein: {float(recognition.get('protein_g', 0) or 0):.1f} g\n"
                f"- Carbs: {float(recognition.get('carbs_g', 0) or 0):.1f} g\n"
                f"- Fat: {float(recognition.get('fat_g', 0) or 0):.1f} g\n"
                f"- Confidence: {confidence:.0f}%"
            ),
            "",
            "**Foods identified**",
            *item_lines,
        ]
        if notes:
            lines.extend(["", "**Notes**", str(notes)])
        lines.extend(
            [
                "",
                "Want me to log this meal for you? Tell me the meal type "
                "(breakfast, lunch, dinner, or snack).",
            ]
        )
        return "\n".join(lines)

    async def _coach_commentary_for_meal(
        self,
        recognition: dict,
        *,
        hint: str | None = None,
    ) -> str:
        if self._llm_provider is None:
            return ""
        prompt = (
            "Given this meal recognition JSON, write 2-4 short coaching sentences: "
            "what looks good, one improvement tip, and how it might fit a balanced day. "
            "Be specific to the foods. Do not repeat the full macro table.\n\n"
            f"Recognition: {recognition}\n"
            f"User hint: {hint or 'none'}"
        )
        try:
            return (
                await self._llm_provider.generate(
                    prompt=prompt,
                    system=(
                        "You are VitaCoach, a friendly nutrition coach. "
                        "Keep the reply concise and practical."
                    ),
                    temperature=0.4,
                    max_tokens=350,
                )
            ).strip()
        except Exception:  # noqa: BLE001
            return ""

    async def _save_assistant_message(self, conversation_id: UUID, content: str) -> None:
        await self._conversation_repo.add_message(
            Message(
                id=uuid4(),
                conversation_id=conversation_id,
                role="assistant",
                content=content or "No response generated.",
                created_at=datetime.now(timezone.utc),
            )
        )
