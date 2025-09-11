# config.py
from pydantic_settings import BaseSettings
from pydantic import EmailStr, SecretStr
from pathlib import Path
import os

class Settings(BaseSettings):
    STRIPE_PUBLIC_KEY: str
    STRIPE_SECRET_KEY: SecretStr
    TELEGRAM_BOT_TOKEN: SecretStr
    TELEGRAM_CHAT_ID: str
    ADMIN_USERNAME: str
    ADMIN_EMAIL: EmailStr
    ADMIN_PASSWORD: SecretStr
    APP_HOST: str = "0.0.0.0"
    APP_PORT: int = 8000
    EMAIL: EmailStr
    PASSWORD_EMAIL: SecretStr
    SECRET_KEY: SecretStr
    ALGORITHM: str = "HS256"
    SESSION_SECRET_KEY: SecretStr
    DATABASE_URL: str
    POSTGRES_USER: str
    POSTGRES_PASSWORD: SecretStr
    POSTGRES_DB: str
    class Config:
        env_file = os.getenv("ENV_FILE", Path(__file__).parents[2] / ".env")
        env_file_encoding = "utf-8"
        extra = "allow"

settings_env = Settings()