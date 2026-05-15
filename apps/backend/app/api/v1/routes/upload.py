"""
Upload route — multipart video upload pipeline with Celery task dispatch.
"""
import os
import uuid
from pathlib import Path

import aiofiles
import structlog
from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.core.config import settings
from app.core.dependencies import CurrentUserId, DBSession
from app.models.models import Clip
from app.tasks.video_tasks import process_video_task

logger = structlog.get_logger(__name__)
router = APIRouter()

ALLOWED_VIDEO_TYPES = {
    "video/mp4", "video/quicktime", "video/x-msvideo",
    "video/webm", "video/x-matroska", "video/mpeg",
}
MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024 * 1024  # 5 GB


@router.post("/video/{project_id}", status_code=status.HTTP_202_ACCEPTED)
async def upload_video(
    project_id: str,
    file: UploadFile = File(...),
    db: DBSession = None,
    user_id: CurrentUserId = None,
):
    """
    Accepts a video file, saves it to disk/S3, creates a Clip record,
    then dispatches a Celery task for processing (transcription, thumbnails, etc.)
    """
    if file.content_type not in ALLOWED_VIDEO_TYPES:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported media type: {file.content_type}",
        )

    clip_id = str(uuid.uuid4())
    safe_name = f"{clip_id}_{file.filename.replace(' ', '_')}"
    upload_dir = Path(settings.LOCAL_UPLOAD_DIR) / project_id
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = upload_dir / safe_name

    # Stream to disk in chunks
    file_size = 0
    total_size = getattr(file, "size", None)
    last_reported_progress = 0

    from app.websockets.manager import manager, make_event
    import asyncio

    async with aiofiles.open(dest, "wb") as out:
        while chunk := await file.read(1024 * 1024):  # 1 MB chunks
            file_size += len(chunk)
            if file_size > MAX_FILE_SIZE_BYTES:
                await out.close()
                dest.unlink(missing_ok=True)
                raise HTTPException(status_code=413, detail="File too large (max 5 GB)")
            await out.write(chunk)
            
            # Broadcast progress every 5%
            if total_size:
                progress = int((file_size / total_size) * 100)
                if progress - last_reported_progress >= 5:
                    last_reported_progress = progress
                    asyncio.create_task(
                        manager.broadcast(
                            project_id, 
                            make_event("clip.upload.progress", {"clip_id": clip_id, "progress": progress})
                        )
                    )

    logger.info("upload.complete", clip_id=clip_id, size=file_size)

    # Persist clip record
    clip = Clip(
        id=clip_id,
        project_id=project_id,
        filename=safe_name,
        original_filename=file.filename,
        storage_path=str(dest),
        file_size=file_size,
        status="processing",
    )
    db.add(clip)
    await db.flush()

    # Dispatch Celery task
    task = process_video_task.apply_async(
        args=[clip_id, str(dest)],
        queue="video",
    )

    return {
        "clip_id": clip_id,
        "task_id": task.id,
        "status": "processing",
        "filename": file.filename,
        "size_bytes": file_size,
    }
