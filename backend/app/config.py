"""App settings, loaded once from environment variables / the .env file.

WHY: secrets must never be hard-coded in source files (they would end up in
git). pydantic-settings reads them from the environment and validates types,
so a missing or wrong value fails loudly at startup instead of mid-request.
"""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# The backend/ folder, worked out from this file's location, so .env is found
# no matter which folder the server is started from.
BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    # Read from backend/.env; ignore unknown keys so extra vars don't crash us.
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", extra="ignore")

    supabase_url: str = ""
    supabase_service_role_key: str = ""
    # Postgres connection string, used ONLY by scripts/migrate.py (not by the running app).
    database_url: str = ""

    groq_api_key: str = ""
    # llama-3.3-70b-versatile was shut down for free/dev tier on 16 Aug 2026.
    # Groq recommends gpt-oss-120b as its replacement for tool calling.
    groq_model: str = "openai/gpt-oss-120b"
    max_agent_steps: int = 6  # safety limit: max LLM<->tool rounds per request

    # Embedding model: multilingual so Roman Urdu / Urdu questions match English bylaws.
    embedding_model: str = "intfloat/multilingual-e5-small"
    # Where the downloaded model is stored. Inside the project so a deploy build can
    # download it once (see render.yaml) instead of on the first user request.
    model_cache_dir: str = str(BASE_DIR / ".model_cache")

    resend_api_key: str = ""
    email_from: str = "SocietyDesk <onboarding@resend.dev>"

    # Comma-separated list so we can allow localhost AND the Vercel URL.
    frontend_url: str = "http://localhost:3000"

    @property
    def cors_origins(self) -> list[str]:
        return [u.strip().rstrip("/") for u in self.frontend_url.split(",") if u.strip()]


@lru_cache  # build Settings once and reuse it (reading .env on every call is wasteful)
def get_settings() -> Settings:
    return Settings()
