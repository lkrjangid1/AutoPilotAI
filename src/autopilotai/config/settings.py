from __future__ import annotations
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from .constants import LLMProvider, StealthMode, StrategyMode


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM
    llm_provider: LLMProvider = LLMProvider.OLLAMA
    ollama_model: str = "llama3"
    ollama_base_url: str = "http://localhost:11434"
    ollama_embedding_model: str = "nomic-embed-text"
    anthropic_api_key: str = ""
    openai_api_key: str = ""
    openai_model: str = "gpt-4o"

    # Database
    db_path: Path = Path("./data/db/autopilotai.db")

    # Security
    encryption_key: str = ""

    # Logging
    log_level: str = "INFO"

    # Concurrency
    max_workers: int = Field(default=3, ge=1, le=5)

    # Scoring
    score_threshold: int = Field(default=70, ge=0, le=100)
    similarity_threshold: float = Field(default=0.85, ge=0.0, le=1.0)

    # Retries
    max_retries: int = Field(default=3, ge=1, le=10)

    # Stealth
    stealth_mode: StealthMode = StealthMode.BALANCED

    # Strategy
    strategy_mode: StrategyMode = StrategyMode.SMART

    # Data directories
    cookies_dir: Path = Path("./data/cookies")
    resumes_dir: Path = Path("./data/resumes")
    logs_dir: Path = Path("./data/logs")
    screenshots_dir: Path = Path("./data/logs/screenshots")

    def ensure_dirs(self) -> None:
        for path in [
            self.db_path.parent,
            self.cookies_dir,
            self.resumes_dir,
            self.logs_dir,
            self.screenshots_dir,
        ]:
            path.mkdir(parents=True, exist_ok=True)


_settings: Settings | None = None


def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
