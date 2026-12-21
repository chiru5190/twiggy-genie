from pathlib import Path
from functools import lru_cache
from typing import Literal
from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

import os
import certifi

os.environ.setdefault("PGSSLROOTCERT", certifi.where())

ROOT = Path(__file__).resolve().parents[3]

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", extra="ignore")
    app_env: Literal["development", "test", "production"] = "development"
    database_url: str = "postgresql+asyncpg://twiggy:twiggy_local@localhost:5432/twiggy"
    jwt_secret: SecretStr
    jwt_issuer: str = "twiggy-genie"
    jwt_audience: str = "twiggy-api"
    public_base_url: str = "http://localhost:8000"
    internal_mcp_url: str = "http://127.0.0.1:8000/mcp"
    gemini_api_key: SecretStr | None = None
    gemini_model: str = "gemini-3.5-flash-lite"

    @field_validator("jwt_secret")
    @classmethod
    def require_secret(cls, value: SecretStr) -> SecretStr:
        if len(value.get_secret_value()) < 32:
            raise ValueError("JWT_SECRET must be at least 32 characters; generate a random secret.")
        return value

@lru_cache
def get_settings() -> Settings:
    return Settings()
