from abc import ABC, abstractmethod
from collections.abc import AsyncIterator
from typing import Any


class LLMProvider(ABC):
    @abstractmethod
    async def generate(
        self,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
    ) -> str: ...

    @abstractmethod
    async def stream(
        self,
        prompt: str,
        system: str | None = None,
        temperature: float = 0.7,
    ) -> AsyncIterator[str]: ...

    @abstractmethod
    async def embed(self, texts: list[str]) -> list[list[float]]: ...

    @abstractmethod
    async def structured_output(
        self,
        prompt: str,
        schema: dict[str, Any],
        system: str | None = None,
    ) -> dict[str, Any]: ...

    async def structured_output_with_image(
        self,
        prompt: str,
        schema: dict[str, Any],
        *,
        image_data_url: str,
        system: str | None = None,
        model: str | None = None,
    ) -> dict[str, Any]:
        raise NotImplementedError("Vision structured output is not supported by this provider")
