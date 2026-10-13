from typing import List, Union
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    PROJECT_NAME: str = "AI Blog Platform"
    API_V1_STR: str = "/api"
    
    # Database
    DATABASE_URL: str = "sqlite:///./blog.db"
    
    # Security
    SECRET_KEY: str = "development-secret-key-change-in-production-123456"
    ENVIRONMENT: str = "development"
    
    # CORS
    CORS_ORIGINS: Union[List[str], str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
    ]

    @field_validator("CORS_ORIGINS", mode="before")
    @classmethod
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str) and not v.startswith("["):
            return [i.strip() for i in v.split(",") if i.strip()]
        elif isinstance(v, (list, str)):
            return v
        raise ValueError(v)

    def validate_security(self):
        """Prevent deployment vulnerabilities by enforcing non-default secrets in production."""
        if self.ENVIRONMENT.lower() == "production":
            if not self.SECRET_KEY or "development" in self.SECRET_KEY.lower() or "change-in-production" in self.SECRET_KEY.lower():
                raise RuntimeError(
                    "CRITICAL SECURITY CONFIGURATION ERROR: Default development SECRET_KEY detected in production mode. "
                    "Set a secure SECRET_KEY in your environment."
                )

    model_config = SettingsConfigDict(
        env_file=(".env", ".env.local", "../.env", "../.env.local"),
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
