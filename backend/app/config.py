from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    # App
    APP_NAME: str = "PaperPilot"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False

    # Database
    DATABASE_URL: str = "sqlite:///./paperpilot.db"
    DATABASE_URL_SYNC: str = "sqlite:///./paperpilot.db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # LLM APIs
    # For Kimi (Moonshot): set LLM_BASE_URL="https://api.moonshot.cn/v1"
    # For OpenAI: leave LLM_BASE_URL empty
    OPENAI_API_KEY: str = ""
    LLM_BASE_URL: str = ""
    DEFAULT_LLM_MODEL: str = "moonshot-v1-8k"
    EMBEDDING_MODEL: str = "text-embedding-3-large"

    # Auth
    SECRET_KEY: str = "paperpilot-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # RAG
    CHUNK_SIZE: int = 1000
    CHUNK_OVERLAP: int = 250
    TOP_K_RETRIEVAL: int = 5
    MAX_TOKENS_PER_RESPONSE: int = 4096

    # PDF Processing
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 50

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()
