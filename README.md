# Transcription & Summarization API

A FastAPI service that recursively transcribes video/audio files using [faster-whisper](https://github.com/SYSTRAN/faster-whisper) and summarizes the resulting subtitles with an LLM via [LangChain](https://python.langchain.com/).

---

## Features

- Recursively scans a folder for video/audio files
- Transcribes each file to `.srt` using faster-whisper (GPU-accelerated)
- Skips files that already have a `.srt` or `.vtt` subtitle next to them
- Summarizes all subtitles into a Markdown study guide via LangChain
- Supports **Ollama**, **Anthropic**, and **Google Gemini** as LLM providers
- Job-based async API — submit a job, poll for status

---

## Project Structure

```
app/
├── main.py               # FastAPI app entry point
├── config.py             # Settings loaded from .env
├── database.py           # SQLite job store
├── worker.py             # Background job logic
├── api/routes.py         # HTTP endpoints
├── models/schemas.py     # Pydantic request/response models
└── services/
    ├── scanner.py        # Recursive file discovery
    ├── transcriber.py    # faster-whisper → .srt
    └── summarizer.py     # LangChain summarization (edit prompt here)
bruno/                    # Bruno API collection for testing
```

---

## Setup

### 1. Clone and create a virtual environment

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your API keys and preferences
```

Key variables:

| Variable | Description | Default |
|---|---|---|
| `CUDA_LIB_BASE` | Path to nvidia package in venv (if CUDA libs not on PATH) | _(empty)_ |
| `WHISPER_DEVICE` | `cuda` or `cpu` | `cuda` |
| `WHISPER_COMPUTE_TYPE` | `float16`, `int8_float16`, `int8` | `float16` |
| `DEFAULT_LLM_PROVIDER` | `ollama`, `anthropic`, `google` | `ollama` |
| `ANTHROPIC_API_KEY` | Required for Anthropic provider | _(empty)_ |
| `GOOGLE_API_KEY` | Required for Google provider | _(empty)_ |
| `OLLAMA_BASE_URL` | Ollama server URL | `http://localhost:11434` |

### 3. Run the server

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`.
Interactive docs: `http://localhost:8000/docs`

---

## API Reference

### `POST /jobs`

Create a new job. Returns immediately with a job ID; processing runs in the background.

**Request body:**

```json
{
  "folder_path": "/absolute/path/to/videos",
  "transcription_model": "large-v3",
  "transcribe_only": false,
  "summarize_only": false,
  "llm_provider": "ollama",
  "llm_model": "llama3.2",
  "output_path": null
}
```

| Field | Type | Description |
|---|---|---|
| `folder_path` | string | Absolute path to folder (searched recursively) |
| `transcription_model` | string | Whisper model size (default: `large-v3`) |
| `transcribe_only` | bool | Only generate `.srt` files, skip summarization |
| `summarize_only` | bool | Only summarize existing subtitles, skip transcription |
| `llm_provider` | string | `ollama` \| `anthropic` \| `google` |
| `llm_model` | string\|null | LLM model name; uses provider default if omitted |
| `output_path` | string\|null | Path for `summary.md`; defaults to `<folder_path>/summary.md` |

**Response:** `202 Accepted` — Job object with `status: "pending"`

### `GET /jobs/{job_id}`

Poll the status of a job.

**Job statuses:** `pending` → `transcribing` → `summarizing` → `completed` / `failed`

**Completed response example:**
```json
{
  "id": "...",
  "status": "completed",
  "result": {
    "transcribed_files": ["/videos/lecture1.srt"],
    "skipped_files": ["/videos/lecture2.srt"],
    "summary_path": "/videos/summary.md"
  }
}
```

### `GET /jobs`

List all jobs (newest first).

---

## Workflow Flags

| Use case | `transcribe_only` | `summarize_only` |
|---|---|---|
| Transcribe + summarize | `false` | `false` |
| Only generate `.srt` files | `true` | `false` |
| Only summarize (subtitles already exist) | `false` | `true` |

---

## Customizing the Summary Prompt

Edit the `SUMMARY_PROMPT` constant in `app/services/summarizer.py`. The placeholder `{transcriptions}` is replaced with the combined subtitle content at runtime.

---

## Testing with Bruno

1. Open [Bruno](https://usebruno.com/) and load the `bruno/` folder as a collection
2. Select the **Local** environment
3. Use the pre-built requests to create jobs and poll their status
