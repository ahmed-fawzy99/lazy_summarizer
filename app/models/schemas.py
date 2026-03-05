from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class LLMProvider(str, Enum):
    ollama = "ollama"
    anthropic = "anthropic"
    google = "google"


class JobStatus(str, Enum):
    pending = "pending"
    transcribing = "transcribing"
    summarizing = "summarizing"
    completed = "completed"
    failed = "failed"


class JobCreate(BaseModel):
    folder_path: str = Field(..., description="Absolute path to the folder containing videos/audio")
    transcription_model: str = Field("large-v3", description="Whisper model size")
    transcribe_only: bool = Field(False, description="Only generate .srt files, skip summarization")
    summarize_only: bool = Field(False, description="Only summarize existing subtitles, skip transcription")
    llm_provider: LLMProvider = Field(LLMProvider.ollama, description="LLM provider to use for summarization")
    llm_model: Optional[str] = Field(None, description="LLM model name (uses provider default if omitted)")
    output_path: Optional[str] = Field(None, description="Path for the summary .md file (defaults to folder_path/summary.md)")


class JobResult(BaseModel):
    transcribed_files: list[str] = []
    skipped_files: list[str] = []
    summary_path: Optional[str] = None


class JobResponse(BaseModel):
    id: str
    status: JobStatus
    options: dict
    result: Optional[dict] = None
    error: Optional[str] = None
    created_at: str
    updated_at: str
