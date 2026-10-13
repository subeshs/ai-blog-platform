from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PORT: int = 8001
    HOST: str = "0.0.0.0"
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    BLOG_API_URL: str = "http://localhost:8000/api"
    BLOG_ADMIN_EMAIL: str = "editor@blogplatform.local"
    BLOG_ADMIN_PASSWORD: str = "admin12345"

    AI_BASE_URL: str = "https://generativelanguage.googleapis.com/v1beta/openai/"
    AI_API_KEY: str = ""
    TIER1_MODEL: str = "gemini-3.6-flash"
    TIER2_MODEL: str = "gemini-3.6-flash"
    TIER1_MAX_TOKENS: int = 1000
    TIER2_MAX_TOKENS: int = 4000
    ALLOW_SIMULATION: bool = False

    DATABASE_URL: str = "sqlite:///./agent.db"
    CACHE_TTL_HOURS: int = 24

    # Telegram Bot Configuration (Editorial review & 1-click publishing)
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""
    TELEGRAM_BOT_ENABLED: bool = True
    TELEGRAM_ALLOWED_USERS: str = ""
    FRONTEND_URL: str = "http://localhost:3000"
    NOTIFY_ON_DISCOVERY: bool = True
    NOTIFY_ON_DRAFT: bool = True

    model_config = SettingsConfigDict(
        env_file=(".env", "BlogAI-Service/.env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        if not self.CORS_ORIGINS:
            return ["*"]
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    def reload_env(self):
        """Re-read .env into settings attributes without restarting process."""
        import os
        from dotenv import dotenv_values
        for path in [".env", "BlogAI-Service/.env", os.path.join(os.path.dirname(__file__), "..", "..", ".env")]:
            if os.path.exists(path):
                vals = dotenv_values(path)
                for k, v in vals.items():
                    if v is not None and hasattr(self, k):
                        setattr(self, k, v)


settings = Settings()


def get_env_dynamic(key: str, default: str = "") -> str:
    """Read configuration value dynamically from settings or .env file on disk."""
    val = getattr(settings, key, None)
    if val:
        return str(val).strip()

    import os
    if key in os.environ and os.environ[key]:
        return str(os.environ[key]).strip()

    from dotenv import dotenv_values
    for path in [".env", "BlogAI-Service/.env", os.path.join(os.path.dirname(__file__), "..", "..", ".env")]:
        if os.path.exists(path):
            vals = dotenv_values(path)
            if key in vals and vals[key]:
                return str(vals[key]).strip()
    return default

