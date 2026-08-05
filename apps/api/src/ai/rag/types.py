from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class RetrievedChunk:
    document_id: str
    source: str
    page: int | None
    score: float
    text: str
    chunk_index: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
