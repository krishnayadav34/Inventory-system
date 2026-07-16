"""
Inventory Management System - Backend API
FastAPI + SQLAlchemy async + SQLite
"""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    app_name: str = "Inventory Management API"
    version: str = "1.0.0"
    debug: bool = True

    # Database — SQLite for dev, PostgreSQL for prod
    database_url: str = "sqlite+aiosqlite:///./inventory.db"
    database_url_sync: str = "sqlite:///./inventory.db"

    # Stock alerts
    low_stock_threshold: int = 10
    critical_stock_threshold: int = 5

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


@lru_cache()
def get_settings() -> Settings:
    return Settings()
