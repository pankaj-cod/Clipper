"""
Export routes — trigger and track video export jobs.
"""
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select

from app.core.dependencies import CurrentUserId, DBSession
from app.models.models import ExportJob
from app.tasks.video_tasks import export_video_task

router = APIRouter()


class ExportRequest(BaseModel):
    project_id: str
    timeline: dict
    settings: dict = {
        "resolution": "1920x1080",
        "fps": 30,
        "crf": 23,
    }


@router.post("/", status_code=status.HTTP_202_ACCEPTED)
async def start_export(payload: ExportRequest, db: DBSession, user_id: CurrentUserId):
    job = ExportJob(
        project_id=payload.project_id,
        settings=payload.settings,
        status="pending",
    )
    db.add(job)
    await db.flush()
    await db.refresh(job)

    task = export_video_task.apply_async(
        args=[job.id, payload.timeline, payload.settings],
        queue="video",
    )
    job.celery_task_id = task.id
    job.status = "running"
    await db.flush()

    return {"export_job_id": job.id, "task_id": task.id, "status": "running"}


@router.get("/{job_id}")
async def get_export_status(job_id: str, db: DBSession, user_id: CurrentUserId):
    result = await db.execute(select(ExportJob).where(ExportJob.id == job_id))
    job = result.scalar_one_or_none()
    if not job:
        raise HTTPException(status_code=404, detail="Export job not found")

    # Also check Celery for live progress
    from app.workers.celery_app import celery_app
    if job.celery_task_id:
        task_result = celery_app.AsyncResult(job.celery_task_id)
        if task_result.state == "PROGRESS":
            return {
                "export_job_id": job_id,
                "status": "running",
                "progress": task_result.info.get("progress", 0),
            }

    return {
        "export_job_id": job_id,
        "status": job.status,
        "progress": job.progress,
        "output_path": job.output_path,
        "error": job.error,
    }
