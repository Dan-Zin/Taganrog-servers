import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Global application settings"""
    DATABASE_URL: str = "postgresql://taganrog_user:taganrog_pass@db:5432/taganrog_db"
    UPLOAD_DIR: str = "/app/uploads"
    MEDIA_URL_PREFIX: str = "/media/"
    ROOT_PATH: str = ""
    
    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()