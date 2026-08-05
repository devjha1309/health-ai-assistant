from pathlib import Path

from fastapi import APIRouter, HTTPException

from src.ai.rag.ingest import ingest_directory
from src.config.settings import get_settings

router = APIRouter(prefix="/ingest", tags=["ingest"])


@router.post("/knowledge")
async def ingest_knowledge() -> dict[str, int | str]:
    settings = get_settings()
    knowledge_dir = Path(settings.knowledge_path)

    try:
        stats = await ingest_directory(knowledge_dir)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return {
        "status": "completed",
        "collection": settings.qdrant_collection,
        **stats,
    }
