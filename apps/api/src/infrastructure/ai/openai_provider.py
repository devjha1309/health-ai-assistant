from collections.abc import AsyncIterator
from typing import Any

from openai import AsyncOpenAI

from src.config.settings import Settings
from src.domain.interfaces.llm_provider import LLMProvider


def _parse_json_content(content: str) -> dict[str, Any]:
    import json
    import re

    text = (content or "").strip()
    if not text:
        return {}

    # Strip reasoning / think blocks from models like Qwen3.
    text = re.sub(r"<think>[\s\S]*?</think>", "", text, flags=re.IGNORECASE).strip()
    text = re.sub(r"<thinking>[\s\S]*?</thinking>", "", text, flags=re.IGNORECASE).strip()
    # If the model never closed the think block, drop everything before the first JSON object.
    if "<think>" in text.lower():
        brace = text.find("{")
        if brace != -1:
            text = text[brace:]

    # Strip markdown fences.
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", text, flags=re.IGNORECASE)
    if fence:
        text = fence.group(1).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{[\s\S]*\}", text)
        if not match:
            return {"raw": content}
        candidate = match.group(0)
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            # Attempt light repair for truncated JSON objects.
            repaired = candidate.rstrip().rstrip(",")
            if repaired.count("{") > repaired.count("}"):
                repaired += "}" * (repaired.count("{") - repaired.count("}"))
            if repaired.count("[") > repaired.count("]"):
                repaired += "]" * (repaired.count("[") - repaired.count("]"))
            try:
                return json.loads(repaired)
            except json.JSONDecodeError:
                return {"raw": content}


class OpenAILLMProvider(LLMProvider):
    """OpenAI-compatible chat provider (OpenAI, Groq, OpenRouter, etc.)."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        kwargs: dict[str, Any] = {"api_key": settings.llm_api_key}
        if settings.resolved_llm_base_url:
            kwargs["base_url"] = settings.resolved_llm_base_url
        self._client = AsyncOpenAI(**kwargs)

    async def generate(
        self,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> str:
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        response = await self._client.chat.completions.create(
            model=self._settings.llm_model,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        return response.choices[0].message.content or ""

    async def stream(
        self,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.7,
    ) -> AsyncIterator[str]:
        messages: list[dict[str, str]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        stream = await self._client.chat.completions.create(
            model=self._settings.llm_model,
            messages=messages,
            temperature=temperature,
            stream=True,
        )
        async for chunk in stream:
            if chunk.choices and chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content

    async def embed(self, texts: list[str]) -> list[list[float]]:
        if self._settings.is_groq_llm:
            raise RuntimeError(
                "Groq does not provide embeddings. Chat works without RAG until "
                "you configure an embedding provider."
            )
        response = await self._client.embeddings.create(
            model=self._settings.embedding_model,
            input=texts,
        )
        return [item.embedding for item in response.data]

    async def structured_output(
        self,
        prompt: str,
        schema: dict[str, Any],
        system: str | None = None,
    ) -> dict[str, Any]:
        messages: list[dict[str, Any]] = []
        sys_content = system or "You are a helpful assistant. Respond with valid JSON."
        messages.append({"role": "system", "content": sys_content})
        messages.append(
            {
                "role": "user",
                "content": f"{prompt}\n\nReturn JSON with keys: {list(schema.keys())}",
            }
        )

        create_kwargs: dict[str, Any] = {
            "model": self._settings.llm_model,
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": 2048,
            "response_format": {"type": "json_object"},
        }

        try:
            response = await self._client.chat.completions.create(**create_kwargs)
        except Exception:
            create_kwargs.pop("response_format", None)
            response = await self._client.chat.completions.create(**create_kwargs)

        return _parse_json_content(response.choices[0].message.content or "{}")

    async def structured_output_with_image(
        self,
        prompt: str,
        schema: dict[str, Any],
        *,
        image_data_url: str,
        system: str | None = None,
        model: str | None = None,
    ) -> dict[str, Any]:
        vision_model = model or self._settings.vision_model or self._settings.llm_model
        sys_content = (
            system
            or "You are a nutrition expert. Respond with valid JSON only. Do not include markdown."
        )
        messages: list[dict[str, Any]] = [
            {"role": "system", "content": sys_content},
            {
                "role": "user",
                "content": [
                    {
                        "type": "text",
                        "text": (
                            f"{prompt}\n\n"
                            f"Return compact JSON with keys: {list(schema.keys())}. "
                            "Limit items to at most 8 foods. "
                            "Include total_calories/total_protein_g/total_carbs_g/total_fat_g. "
                            "No markdown fences."
                        ),
                    },
                    {
                        "type": "image_url",
                        "image_url": {"url": image_data_url},
                    },
                ],
            },
        ]

        # Qwen vision on Groq often emits <think> blocks that break json_object mode.
        create_kwargs: dict[str, Any] = {
            "model": vision_model,
            "messages": messages,
            "temperature": 0.1,
            "max_tokens": 4096,
        }

        last_error: Exception | None = None
        for attempt in range(3):
            try:
                response = await self._client.chat.completions.create(**create_kwargs)
                parsed = _parse_json_content(response.choices[0].message.content or "{}")
                if parsed and "raw" not in parsed:
                    return parsed

                # One stricter retry if parsing failed.
                messages[0]["content"] = (
                    "Output ONLY a single JSON object. No thinking, no markdown, no prose."
                )
                response = await self._client.chat.completions.create(**create_kwargs)
                return _parse_json_content(response.choices[0].message.content or "{}")
            except Exception as exc:  # noqa: BLE001
                last_error = exc
                message = str(exc).lower()
                if "rate_limit" in message or "429" in message:
                    import asyncio

                    await asyncio.sleep(2.5 * (attempt + 1))
                    continue
                raise

        assert last_error is not None
        raise last_error
