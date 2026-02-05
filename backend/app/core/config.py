from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    # Database
    turso_database_url: str
    turso_auth_token: str

    # DuckDB
    duckdb_path: str = "data/duckdb/main.db"

    # External Services
    smartlead_api_key: Optional[str] = None

    # AI Services
    openai_api_key: Optional[str] = None

    # Environment
    environment: str = "development"
    debug: bool = False

    # CORS
    allowed_origins: list[str] = ["http://localhost:3000", "http://localhost:5173", "http://localhost:5174"]

    class Config:
        env_file = ".env"

settings = Settings()