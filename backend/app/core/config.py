import secrets
from pathlib import Path

from pydantic_settings import BaseSettings

# Published in the source, so it must never actually sign tokens.
DEFAULT_SECRET_KEY = "talentos-dev-secret-change-in-production"
SECRET_KEY_FILE = Path(__file__).resolve().parents[2] / ".secret_key"


class Settings(BaseSettings):
    APP_NAME: str = "TalentOS AI"
    SECRET_KEY: str = DEFAULT_SECRET_KEY
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    DATABASE_URL: str = "sqlite:///./talentos.db"
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"
    UPLOAD_DIR: str = "./uploads"

    # ---- Platform (v3): tiers, flags, AI providers, observability ----
    # Subscription tier of this deployment: lite | pro | enterprise.
    # Default enterprise = every existing feature stays on (backward compatible).
    TALENTOS_TIER: str = "enterprise"
    # Comma-separated flag channels to enable: internal_beta, experimental
    TALENTOS_FLAGS: str = ""

    # AI provider: openai | anthropic | gemini | azure | ollama | local
    AI_PROVIDER: str = "openai"
    OLLAMA_BASE_URL: str = "http://localhost:11434/v1"
    OLLAMA_MODEL: str = "llama3.2:1b"
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-sonnet-5"
    GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.0-flash"
    AZURE_OPENAI_API_KEY: str = ""
    AZURE_OPENAI_ENDPOINT: str = ""
    AZURE_OPENAI_DEPLOYMENT: str = ""

    # Structured JSON logs (one JSON object per line) instead of plain text
    LOG_JSON: bool = False

    class Config:
        env_file = ".env"
        extra = "ignore"


def _ensure_secret_key(s: Settings) -> None:
    """Without SECRET_KEY in .env, use a random per-install key kept in
    backend/.secret_key instead of the default anyone could forge JWTs with."""
    if s.SECRET_KEY != DEFAULT_SECRET_KEY:
        return
    try:
        key = SECRET_KEY_FILE.read_text(encoding="utf-8").strip()
    except OSError:
        key = ""
    if len(key) < 32:
        key = secrets.token_urlsafe(48)
        try:
            SECRET_KEY_FILE.write_text(key, encoding="utf-8")
        except OSError:
            pass  # read-only install: the key lives for this process only
    s.SECRET_KEY = key


settings = Settings()
_ensure_secret_key(settings)
