from functools import lru_cache

from pydantic import Field, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(default="VitaCoach Health AI API", alias="APP_NAME")
    app_env: str = Field(default="development", alias="APP_ENV")
    debug: bool = Field(default=False, alias="DEBUG")
    api_v1_prefix: str = Field(default="/api/v1", alias="API_V1_PREFIX")
    allowed_origins: str = Field(
        default="http://localhost:3000,http://localhost:5173,http://localhost:3010",
        alias="ALLOWED_ORIGINS",
    )
    secret_key: str = Field(
        default="change-me-for-oauth-state-signing",
        alias="SECRET_KEY",
    )

    database_url: str = Field(
        default="postgresql+asyncpg://postgres:postgres@localhost:5432/health_ai",
        alias="DATABASE_URL",
    )
    redis_url: str = Field(default="redis://localhost:6379/0", alias="REDIS_URL")

    qdrant_url: str = Field(default="http://localhost:6333", alias="QDRANT_URL")
    qdrant_collection: str = Field(default="health_knowledge", alias="QDRANT_COLLECTION")
    qdrant_api_key: str | None = Field(default=None, alias="QDRANT_API_KEY")

    openai_api_key: str = Field(default="", alias="OPENAI_API_KEY")
    groq_api_key: str = Field(default="", alias="GROQ_API_KEY")
    llm_base_url: str | None = Field(default=None, alias="LLM_BASE_URL")
    llm_model: str = Field(default="llama-3.3-70b-versatile", alias="LLM_MODEL")
    vision_model: str = Field(default="qwen/qwen3.6-27b", alias="VISION_MODEL")
    embedding_model: str = Field(default="text-embedding-3-large", alias="EMBEDDING_MODEL")

    rag_chunk_size: int = 800
    rag_chunk_overlap: int = 120
    rag_top_k: int = 12
    rag_rerank_top_n: int = 6
    rag_rrf_k: int = 60

    conversation_memory_window: int = 20
    conversation_memory_ttl_seconds: int = 86_400

    jwt_secret_key: str = Field(
        default="change-me-to-a-secure-random-string",
        alias="JWT_SECRET_KEY",
    )
    jwt_refresh_secret_key: str = Field(
        default="change-me-to-another-secure-random-string",
        alias="JWT_REFRESH_SECRET_KEY",
    )
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    jwt_access_token_expire_minutes: int = Field(
        default=1440,
        alias="JWT_ACCESS_TOKEN_EXPIRE_MINUTES",
    )
    jwt_refresh_token_expire_days: int = Field(
        default=7,
        alias="JWT_REFRESH_TOKEN_EXPIRE_DAYS",
    )

    google_client_id: str = Field(default="", alias="GOOGLE_CLIENT_ID")
    google_client_secret: str = Field(default="", alias="GOOGLE_CLIENT_SECRET")
    google_redirect_uri: str = Field(
        default="http://localhost:8000/api/v1/auth/google/callback",
        alias="GOOGLE_REDIRECT_URI",
    )

    celery_broker_url: str = Field(
        default="redis://localhost:6379/1",
        alias="CELERY_BROKER_URL",
    )
    celery_result_backend: str = Field(
        default="redis://localhost:6379/2",
        alias="CELERY_RESULT_BACKEND",
    )

    knowledge_path: str = Field(
        default="/app/knowledge",
        alias="KNOWLEDGE_PATH",
    )

    @computed_field  # type: ignore[prop-decorator]
    @property
    def origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",") if origin.strip()]

    @property
    def llm_api_key(self) -> str:
        return (self.groq_api_key or self.openai_api_key or "").strip()

    @property
    def resolved_llm_base_url(self) -> str | None:
        if self.llm_base_url:
            return self.llm_base_url
        if self.groq_api_key:
            return "https://api.groq.com/openai/v1"
        return None

    @property
    def is_groq_llm(self) -> bool:
        base = (self.resolved_llm_base_url or "").lower()
        return bool(self.groq_api_key) or "groq.com" in base


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
