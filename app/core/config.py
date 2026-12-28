
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    APP_NAME: str = "Driver HOS Compliance & Violation Auditor"
    APP_VERSION: str = "1.0.0"

    # Production-safe default. Enable explicitly in local .env.
    DEBUG: bool = False

    DATABASE_URL: str
    DEFAULT_TIMEZONE: str = "America/Chicago"

    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()
