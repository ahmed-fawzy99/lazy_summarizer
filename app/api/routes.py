import uuid
import logging
from fastapi import APIRouter, BackgroundTasks, HTTPException
from app.models.schemas import JobCreate, JobResponse
from app import database as db
from app.worker import run_job

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.post("", response_model=JobResponse, status_code=202)
def create_job(payload: JobCreate, background_tasks: BackgroundTasks):
    """Create a new transcription/summarization job and start it in the background."""
    job_id = str(uuid.uuid4())
    options = payload.model_dump()
    db.create_job(job_id, options)
    background_tasks.add_task(run_job, job_id)
    logger.info("Job %s created for folder: %s", job_id, payload.folder_path)
    return db.get_job(job_id)


@router.get("", response_model=list[JobResponse])
def list_jobs():
    """List all jobs ordered by creation time (newest first)."""
    return db.list_jobs()


@router.get("/{job_id}", response_model=JobResponse)
def get_job(job_id: str):
    """Get the status and result of a specific job."""
    job = db.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")
    return job
