from pydantic import BaseModel
from pydantic_settings import BaseSettings
from dotenv import load_dotenv
import os

load_dotenv()  # reads variables from a .env file and sets them in os.environ


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "SupportOps"
    APP_VERSION: str = "0.1.0"
    DEBUG: bool = False
    ENVIRONMENT: str = "development"

    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL")
    DATABASE_SYNC_URL: str = os.getenv("DATABASE_URL")
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 5
    DB_POOL_TIMEOUT: int = 30
    DB_POOL_RECYCLE: int = 1800
    DB_POOL_PRE_PING: bool = True

    # Agent / Tool Resilience
    TOOL_TIMEOUT_SECONDS: float = 10.0
    LLM_RETRY_ATTEMPTS: int = 3
    LLM_RETRY_BASE_DELAY: float = 0.5
    MAX_CHAT_INPUT_LENGTH: int = 4000

    # Rate Limiting
    RATE_LIMIT_CHAT_REQUESTS: int = 20
    RATE_LIMIT_CHAT_WINDOW_SECONDS: int = 60
    RATE_LIMIT_AUTH_REQUESTS: int = 15
    RATE_LIMIT_AUTH_WINDOW_SECONDS: int = 60

    # Logging
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO")

    # Google Gemini Embedding Config
    EMBEDDING_MODEL: str = "models/gemini-embedding-001"
    EMBEDDING_DIMENSIONS: int = 1536
    DEFAULT_CHAT_MODEL: str = "gemini-3.5-flash-lite"
    QUERY_REWRITE: bool = True
    TOP_K: int = 15

    # Auth / JWT
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "")
    JWT_ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
        os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "")
    )


settings = Settings()
