import logging
from fastapi import FastAPI
from app.api.routes import router
from app import database as db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

app = FastAPI(
    title="Transcription & Summarization API",
    description="Transcribe videos/audio with faster-whisper and summarize with LangChain.",
    version="1.0.0",
)

app.include_router(router)


@app.on_event("startup")
def on_startup():
    db.init_db()
