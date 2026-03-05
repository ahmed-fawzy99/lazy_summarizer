from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    # Optional CUDA library path workaround (set if faster-whisper can't find CUDA libs)
    cuda_lib_base: Optional[str] = None

    # Whisper device config
    whisper_device: str = "cuda"
    whisper_compute_type: str = "float16"

    # LLM provider API keys
    anthropic_api_key: Optional[str] = None
    google_api_key: Optional[str] = None
    ollama_base_url: str = "http://localhost:11434"

    # Defaults
    default_transcription_model: str = "large-v3"
    default_llm_provider: str = "ollama"
    default_llm_model: Optional[str] = None  # falls back to per-provider default

    # SQLite database file path
    database_path: str = "jobs.db"

    class Config:
        env_file = ".env"


settings = Settings()

# Default LLM model per provider
PROVIDER_DEFAULT_MODELS = {
    "ollama": "qwen:7b",
    "anthropic": "claude-sonnet-4-6",
    "google": "gemini-2.0-flash",
}
