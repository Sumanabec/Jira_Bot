from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=BACKEND_DIR / ".env", extra="ignore")

    atlassian_client_id: str = ""
    atlassian_client_secret: str = ""
    token_encryption_key: str
    app_url: str = "http://localhost:3000"
    database_url: str = f"sqlite:///{BACKEND_DIR / 'app.db'}"
    session_hours: int = 12
    llm_model: str = ""
    allowed_cloud_ids: str = ""

    @property
    def allowed_sites(self) -> set[str]:
        return {s.strip() for s in self.allowed_cloud_ids.split(",") if s.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
