from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Konfiguracja aplikacji wczytywana ze zmiennych srodowiskowych / pliku .env."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    secret_key: str = "zmien-mnie-na-bardzo-tajny-losowy-klucz"
    access_token_expire_minutes: int = 60
    jwt_algorithm: str = "HS256"

    database_url: str = "sqlite:///./crypto.db"

    coincap_api_key: str = ""
    coincap_base_url: str = "https://rest.coincap.io/v3"

    binance_base_url: str = "https://data-api.binance.vision"


@lru_cache
def get_settings() -> Settings:
    return Settings()
