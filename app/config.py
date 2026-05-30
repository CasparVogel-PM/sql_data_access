from pydantic_settings import BaseSettings
from pathlib import Path


class Settings(BaseSettings):
    APP_NAME: str = "Campaign Manager"
    DATABASE_URL: str = "sqlite:///./campaigns.db"
    RSA_PRIVATE_KEY_PATH: Path = Path(__file__).parent.parent / "keys" / "private.pem"
    RSA_PUBLIC_KEY_PATH: Path = Path(__file__).parent.parent / "keys" / "public.pem"
    ACCESS_TOKEN_EXPIRE_SECONDS: int = 3600
    REFRESH_TOKEN_EXPIRE_SECONDS: int = 604800
    RATE_LIMIT_PER_MINUTE: int = 120

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
