from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for local development and Cloud Run."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "vertex-agentic-rag"
    environment: Literal["local", "cloud"] = "local"
    google_cloud_project: str = Field(default="", alias="GOOGLE_CLOUD_PROJECT")
    google_cloud_location: str = Field(default="us-central1", alias="GOOGLE_CLOUD_LOCATION")
    vertex_model: str = Field(default="gemini-2.5-flash", alias="VERTEX_MODEL")
    storage_bucket: str = Field(default="", alias="STORAGE_BUCKET")
    use_cloud_logging: bool = Field(default=False, alias="USE_CLOUD_LOGGING")
    max_context_chunks: int = Field(default=5, alias="MAX_CONTEXT_CHUNKS")

    @property
    def vertex_enabled(self) -> bool:
        return bool(self.google_cloud_project and self.google_cloud_location)


@lru_cache
def get_settings() -> Settings:
    return Settings()
