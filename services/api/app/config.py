from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = (
        "postgresql+psycopg://vendorbridge:vendorbridge_local@postgres:5432/vendorbridge"
    )
    app_env: str = "local"
    app_version: str = "0.1.0"
    log_level: str = "INFO"
    service_name: str = "vendorbridge-api"
    inspect_timeout_seconds: float = 4.0
    inspect_max_body_bytes: int = 128 * 1024
    inspect_preview_limit: int = 2
    user_agent: str = "VendorBridge-Catalog/0.1.0"


@lru_cache
def get_settings() -> Settings:
    return Settings()
