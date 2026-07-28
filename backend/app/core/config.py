from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Environment-backed application settings."""

    app_name: str = "驭程 NEXDRIVE"
    api_prefix: str = "/api"
    database_url: str = "sqlite:///./data/nexdrive.db"
    jwt_secret_key: str | None = None
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440
    cors_origins: str = "http://localhost:8501"
    log_level: str = "INFO"
    timezone: str = "Asia/Shanghai"
    dashscope_api_key: str | None = None
    chat_model_name: str = "qwen-plus"
    embedding_model_name: str = "text-embedding-v4"
    amap_web_key: str | None = None
    qweather_api_host: str | None = None
    qweather_api_key: str | None = None
    rag_chunk_size: int = Field(default=500, ge=100, le=4000)
    rag_chunk_overlap: int = Field(default=80, ge=0, le=1000)
    rag_top_k: int = Field(default=4, ge=1, le=20)

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    @field_validator("qweather_api_host")
    @classmethod
    def normalize_host(cls, value: str | None) -> str | None:
        if not value:
            return None
        return value.rstrip("/")

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def data_dir(self) -> Path:
        return BACKEND_DIR / "data"


@lru_cache
def get_settings() -> Settings:
    return Settings()
