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

    # Telegram Bot Configuration (Optional for notifications & alerts)
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_CHAT_ID: str = ""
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


settings = Settings()
