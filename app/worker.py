import logging
from pathlib import Path
from app import database as db
from app.services.scanner import find_media_files, find_subtitle_files, subtitle_exists, srt_path_for
from app.services.transcriber import transcribe_file
from app.services.summarizer import summarize

logger = logging.getLogger(__name__)


def run_job(job_id: str) -> None:
    """
    Execute a transcription/summarization job.
    This runs in a background thread — all errors are caught and stored on the job.
    """
    job = db.get_job(job_id)
    if job is None:
        logger.error("Job %s not found", job_id)
        return

    opts = job["options"]
    folder_path = opts["folder_path"]
    transcription_model = opts.get("transcription_model", "large-v3")
    transcribe_only = opts.get("transcribe_only", False)
    summarize_only = opts.get("summarize_only", False)
    llm_provider = opts.get("llm_provider", "ollama")
    llm_model = opts.get("llm_model")
    output_path = opts.get("output_path")

    transcribed_files: list[str] = []
    skipped_files: list[str] = []

    try:
        # ------------------------------------------------------------------
        # STEP 1: Transcription
        # ------------------------------------------------------------------
        if not summarize_only:
            db.update_job_status(job_id, "transcribing")
            media_files = find_media_files(folder_path)
            logger.info("Job %s: found %d media file(s)", job_id, len(media_files))

            for media_path in media_files:
                if subtitle_exists(media_path):
                    logger.info("Skipping (subtitle exists): %s", media_path)
                    skipped_files.append(str(srt_path_for(media_path)))
                else:
                    srt = transcribe_file(media_path, model_size=transcription_model)
                    transcribed_files.append(str(srt))

        # ------------------------------------------------------------------
        # STEP 2: Summarization
        # ------------------------------------------------------------------
        summary_path_str: str | None = None

        if not transcribe_only:
            db.update_job_status(job_id, "summarizing")

            # Collect subtitle paths: freshly transcribed + pre-existing
            all_subtitle_paths: list[Path] = []

            if summarize_only:
                # Use all subtitle files found in the folder
                all_subtitle_paths = find_subtitle_files(folder_path)
            else:
                # Use the ones we just produced + any that were skipped (already existed)
                all_subtitle_paths = [Path(p) for p in transcribed_files + skipped_files if Path(p).exists()]

            if not all_subtitle_paths:
                logger.warning("Job %s: no subtitle files found for summarization", job_id)
            else:
                resolved_output = Path(output_path) if output_path else Path(folder_path) / "summary.md"
                summary_path = summarize(
                    subtitle_paths=all_subtitle_paths,
                    output_path=resolved_output,
                    provider=llm_provider,
                    model=llm_model,
                )
                summary_path_str = str(summary_path)

        # ------------------------------------------------------------------
        # Done
        # ------------------------------------------------------------------
        db.update_job_result(job_id, {
            "transcribed_files": transcribed_files,
            "skipped_files": skipped_files,
            "summary_path": summary_path_str,
        })
        logger.info("Job %s completed", job_id)

    except Exception as exc:
        logger.exception("Job %s failed: %s", job_id, exc)
        db.update_job_error(job_id, str(exc))
