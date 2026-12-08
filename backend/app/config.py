"""Load settings from environment variables.

Nothing secret or environment-specific is hardcoded. Copy `.env.example` to
`.env` and fill in real values on your machine. That file is gitignored.
"""

from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/ directory (parent of this app/ package). The .env file lives here,
# so we point at it by path. That way the app finds it even if you start
# uvicorn from another folder.
BACKEND_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Values the process reads from the environment or backend/.env."""

    # Required to boot. The API cannot guess where MySQL or the frontend live.
    database_url: str
    frontend_origin: str

    # Read now so later phases do not need a new config shape. Unused in Phase 1.
    jwt_secret: str | None = None
    jwt_expire_minutes: int = 1440
    llm_provider: str = "gemini"
    llm_api_key: str | None = None
    llm_model: str | None = None

    model_config = SettingsConfigDict(
        env_file=BACKEND_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("frontend_origin")
    @classmethod
    def strip_origin_slash(cls, value: str) -> str:
        # Browsers send Origin without a trailing slash. A slash in .env
        # would make CORS reject the real frontend.
        return value.rstrip("/")


settings = Settings()
