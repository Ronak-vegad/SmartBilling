"""Application configuration using pydantic-settings."""

from pydantic_settings import BaseSettings
from typing import List
import os


class Settings(BaseSettings):
    # Database
    database_url: str = "postgresql+asyncpg://smartbill:smartbill123@localhost:5432/smartbilling"
    database_url_sync: str = "postgresql://smartbill:smartbill123@localhost:5432/smartbilling"

    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.2"
    ollama_embed_model: str = "nomic-embed-text"

    # Storage
    pdf_storage_path: str = "./storage/pdfs"
    faiss_index_path: str = "./faiss_index"

    # App
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # Tesseract
    tesseract_cmd: str = "tesseract"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.cors_origins.split(",")]

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()

# Ensure storage directories exist
os.makedirs(settings.pdf_storage_path, exist_ok=True)
os.makedirs(settings.faiss_index_path, exist_ok=True)
