from pydantic import BaseModel


class IngestDocumentRequest(BaseModel):
    content: str
    metadata: dict | None = None


class SearchRequest(BaseModel):
    query: str
    limit: int = 10
    filters: dict | None = None


class SearchResultResponse(BaseModel):
    id: str
    score: float | None = None
    payload: dict | None = None


class IngestResponse(BaseModel):
    id: str | None = None
    status: str
    reason: str | None = None
