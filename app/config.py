# config.py
from pydantic_settings import BaseSettings
from pydantic import EmailStr, SecretStr, Field, validator
from pathlib import Path
from dotenv import load_dotenv
import sys


load_dotenv()

if not Path(".env").exists():
    print("❌ File .env not found. Please create it from .env.example.")
    sys.exit(1)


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

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings_env = Settings()