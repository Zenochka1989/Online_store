# config.py
from pydantic_settings import BaseSettings
from pydantic import EmailStr, SecretStr
from pathlib import Path


class Settings(BaseSettings):
    STRIPE_PUBLIC_KEY: str
    STRIPE_SECRET_KEY: SecretStr
    TELEGRAM_BOT_TOKEN: SecretStr
    TELEGRAM_CHAT_ID: str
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
    class Config:
        env_file = Path(__file__).parent / ".env"

    DATABASE_URL: str = "sqlite:///./app/shop.db"

    class Config:
        env_file = ".env"

        env_file_encoding = "utf-8"

settings_env = Settings()