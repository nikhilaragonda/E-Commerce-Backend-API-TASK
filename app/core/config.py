import os
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    PROJECT_NAME: str = "FastAPI E-Commerce Backend"
    SECRET_KEY: str = "9e2c6f1406857945ad7f975dcf134c442cf893e430f81d11ff3c434948a3068e"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    DATABASE_URL: str = "sqlite:///./app.db"
    UPLOAD_DIR: str = "static/uploads"

    class Config:
        env_file = ".env"

settings = Settings()
