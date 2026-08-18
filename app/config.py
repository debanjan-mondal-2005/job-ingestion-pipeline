from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    app_name: str = "Job Ingestion Pipeline"
    app_version: str = "1.0.0"

    source_url: str = ""

    request_timeout: int = 15
    max_retries: int = 3
    retry_delay: float = 2.0

    database_url: str = "sqlite:///./jobs.db"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
settings = Settings()