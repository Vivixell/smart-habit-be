from pydantic_settings import BaseSettings
from typing import List

class Settings(BaseSettings):
    PROJECT_NAME: str = "Smart Habit Tracker API"
    PROJECT_VERSION: str = "0.1.0"

    DATABASE_URL: str
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days for mobile

    CORS_ORIGINS: List[str] = ["*"]  # restrict in production
    
    # Email settings
    SMTP_HOST: str
    SMTP_PORT: int
    SMTP_USER: str
    SMTP_PASS: str
    SMTP_FROM: str
    CONTACT_RECEIVER_EMAIL: str

    class Config:
        env_file = ".env"

settings = Settings()

