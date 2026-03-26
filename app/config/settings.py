from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite+aiosqlite:///./data_ingestion.db"
    BATCH_SIZE: int = 5000
    MAX_ERRORS_BEFORE_WARNING: float = 0.5

    class Config:
        env_file = ".env"


settings = Settings()
