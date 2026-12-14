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

    # JWT_SECRET is required from Phase 2 onwards. The app refuses to start
    # without it so a misconfigured deployment fails loudly, not silently.
    jwt_secret: str
    jwt_expire_minutes: int = 1440

    # LLM settings — unused until Phase 11.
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

    @field_validator("jwt_secret")
    @classmethod
    def require_jwt_secret(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError(
                "JWT_SECRET must be set in backend/.env. "
                "Generate one with: python -c \"import secrets; print(secrets.token_hex(32))\""
            )
        return value


settings = Settings()
