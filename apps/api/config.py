"""Application configuration."""
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Literal


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env", 
        env_file_encoding="utf-8",
        extra="ignore"
    )

    database_path: str = "./data/shopsight.db"
    llm_provider: Literal["local", "hosted", "ollama", "composite"] = "local"
    
    # Hosted LLM providers
    openai_api_key: str | None = None
    anthropic_api_key: str | None = None
    
    # Ollama settings
    ollama_model: str = "qwen2.5:7b-instruct"
    ollama_url: str = "http://localhost:11434"
    ollama_timeout: int = 30
    ollama_retries: int = 2
    
    api_host: str = "0.0.0.0"
    api_port: int = 8000


settings = Settings()
