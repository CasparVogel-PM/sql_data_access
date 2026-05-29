from pydantic import BaseSettings, Field
from typing import Optional
from pathlib import Path


class Settings(BaseSettings):
    APP_NAME: str = "Campaign Manager"
    DATABASE_URL: str = Field(..., env="DATABASE_URL")
    RSA_PRIVATE_KEY_PATH: Optional[Path] = Field(None, env="RSA_PRIVATE_KEY_PATH")
    RSA_PUBLIC_KEY_PATH: Optional[Path] = Field(None, env="RSA_PUBLIC_KEY_PATH")
    ACCESS_TOKEN_EXPIRE_SECONDS: int = 3600
    REFRESH_TOKEN_EXPIRE_SECONDS: int = 60 * 60 * 24 * 7
    RATE_LIMIT_PER_MINUTE: int = 120
    RATE_LIMIT_BURST: int = 40

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
