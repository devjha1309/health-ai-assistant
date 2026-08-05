"""Helpers for constructing OpenAI-compatible chat models (OpenAI/Groq/etc.)."""

from __future__ import annotations

from typing import Any

from langchain_openai import ChatOpenAI

from src.config.settings import Settings, settings as default_settings


def build_chat_model(
    app_settings: Settings | None = None,
    *,
    temperature: float = 0.2,
    model: str | None = None,
) -> ChatOpenAI:
    cfg = app_settings or default_settings
    kwargs: dict[str, Any] = {
        "model": model or cfg.llm_model,
        "api_key": cfg.llm_api_key,
        "temperature": temperature,
    }
    if cfg.resolved_llm_base_url:
        kwargs["base_url"] = cfg.resolved_llm_base_url
    return ChatOpenAI(**kwargs)


def llm_is_configured(app_settings: Settings | None = None) -> bool:
    cfg = app_settings or default_settings
    key = cfg.llm_api_key
    if not key:
        return False
    if key.startswith("sk-your-"):
        return False
    return True
