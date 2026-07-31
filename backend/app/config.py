from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuración cargada desde variables de entorno."""

    # LLM
    llm_provider: str = Field(default="openai", description="Proveedor LLM")
    llm_model: str = Field(default="gpt-4o-mini")
    llm_temperature: float = Field(default=0.1, ge=0.0, le=2.0)
    openai_api_key: str = Field(default="", description="Clave API OpenAI")

    # Embeddings
    embedding_model: str = Field(default="text-embedding-3-small")

    # API
    api_host: str = Field(default="0.0.0.0")
    api_port: int = Field(default=8000)
    api_cors_origins: str = Field(default="http://localhost:5173")

    # Observabilidad
    langchain_tracing_v2: bool = Field(default=False)
    langchain_api_key: str = Field(default="")
    langchain_project: str = Field(default="emermedica-triage")

    # Logging
    log_level: str = Field(default="INFO")
    audit_log_path: str = Field(default="./logs/audit.log")

    # RAG
    rag_top_k: int = Field(default=3, ge=1, le=10)
    protocols_path: str = Field(default="./app/rag/protocols")

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("api_cors_origins")
    @classmethod
    def _split_origins(cls, v: str) -> str:  # noqa: D401
        return v

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.api_cors_origins.split(",") if o.strip()]

    @property
    def protocols_dir(self) -> Path:
        return Path(self.protocols_path).resolve()

    @property
    def audit_log_file(self) -> Path:
        p = Path(self.audit_log_path).resolve()
        p.parent.mkdir(parents=True, exist_ok=True)
        return p


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Devuelve una instancia cacheada de Settings."""
    return Settings()
