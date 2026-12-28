"""Application settings, read from environment variables.

``main.py`` loads ``.env.local`` into the environment before the app is
built. Settings never read a ``.env`` file themselves, so tests only see
the values they pass in.
"""

from functools import lru_cache
from typing import Optional

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=None, extra="ignore")

    environment: str = "development"
    # Path to a Firebase service-account JSON file kept outside the repo.
    google_application_credentials: Optional[str] = None
    groq_api_key: Optional[SecretStr] = None


@lru_cache
def get_settings() -> Settings:
    """Settings from the environment, built once."""
    return Settings()
