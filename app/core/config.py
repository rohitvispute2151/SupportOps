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

    # Google Gemini Embedding Config
    EMBEDDING_MODEL: str = "models/gemini-embedding-001"
    EMBEDDING_DIMENSIONS: int = 1536
    DEFAULT_CHAT_MODEL: str = "gemini-3.5-flash-lite"


settings = Settings()
