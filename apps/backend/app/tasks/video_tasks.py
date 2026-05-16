"""
Video processing Celery tasks.
"""
import structlog
from celery import Task

from app.workers.celery_app import celery_app

logger = structlog.get_logger(__name__)


class VideoTask(Task):
    """Base task with shared resources (e.g. DB connection reuse)."""
    abstract = True

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        logger.error("video_task.failed", task_id=task_id, exc=str(exc))

    def on_success(self, retval, task_id, args, kwargs):
        logger.info("video_task.success", task_id=task_id)


@celery_app.task(
    bind=True,
    base=VideoTask,
    name="app.tasks.video_tasks.process_video_task",
    max_retries=3,
    default_retry_delay=30,
)
def process_video_task(self, clip_id: str, file_path: str) -> dict:
    """
    Full video processing pipeline:
      1. Probe metadata (duration, fps, codec, resolution)
      2. Generate thumbnail
      3. Transcode to HLS (optional)
      4. Dispatch transcription AI task
    """
    import asyncio

    from app.services.video.processor import VideoProcessor

    logger.info("video_task.start", clip_id=clip_id, file_path=file_path)

    try:
        processor = VideoProcessor(clip_id=clip_id, file_path=file_path)

        # Update progress via WebSocket event
        self.update_state(state="PROGRESS", meta={"step": "probing", "progress": 10})
        metadata = processor.probe_metadata()

        self.update_state(state="PROGRESS", meta={"step": "thumbnail", "progress": 30})
        thumbnail_path = processor.generate_thumbnail()

        # Persist metadata + status back to the Clip record
        self.update_state(state="PROGRESS", meta={"step": "saving", "progress": 80})

        async def _update_clip():
            from app.db.session import sessionmanager
            from app.models.models import Clip as ClipModel
            from sqlalchemy import select

            await sessionmanager.init()
            async with sessionmanager.session() as session:
                result = await session.execute(
                    select(ClipModel).where(ClipModel.id == clip_id)
                )
                clip = result.scalar_one_or_none()
                if clip:
                    clip.duration = metadata.get("duration")
                    clip.width = metadata.get("width")
                    clip.height = metadata.get("height")
                    clip.fps = metadata.get("fps")
                    clip.codec = metadata.get("codec")
                    clip.thumbnail_path = thumbnail_path
                    clip.status = "ready"

        import asyncio
        asyncio.run(_update_clip())
        logger.info("video_task.clip_updated", clip_id=clip_id, status="ready")

        self.update_state(state="PROGRESS", meta={"step": "done", "progress": 100})

        # Queue transcription
        transcribe_video_task.apply_async(args=[clip_id, file_path], queue="ai")

        return {
            "clip_id": clip_id,
            "metadata": metadata,
            "thumbnail_path": thumbnail_path,
        }
    except Exception as exc:
        # Mark clip as error in DB on failure
        try:
            async def _mark_error():
                from app.db.session import sessionmanager
                from app.models.models import Clip as ClipModel
                from sqlalchemy import select

                await sessionmanager.init()
                async with sessionmanager.session() as session:
                    result = await session.execute(
                        select(ClipModel).where(ClipModel.id == clip_id)
                    )
                    clip = result.scalar_one_or_none()
                    if clip:
                        clip.status = "error"

            import asyncio
            asyncio.run(_mark_error())
        except Exception:
            logger.exception("video_task.error_update_failed", clip_id=clip_id)

        logger.exception("video_task.error", clip_id=clip_id)
        raise self.retry(exc=exc)


@celery_app.task(
    bind=True,
    base=VideoTask,
    name="app.tasks.video_tasks.export_video_task",
    max_retries=2,
)
def export_video_task(self, export_job_id: str, timeline_data: dict, settings: dict) -> dict:
    """
    Render timeline to final video file using FFmpeg.
    """
    from app.services.video.exporter import VideoExporter

    logger.info("export_task.start", export_job_id=export_job_id)
    try:
        exporter = VideoExporter(export_job_id=export_job_id, timeline=timeline_data, settings=settings)
        output_path = exporter.render()
        return {"export_job_id": export_job_id, "output_path": output_path}
    except Exception as exc:
        logger.exception("export_task.error", export_job_id=export_job_id)
        raise self.retry(exc=exc)


@celery_app.task(
    bind=True,
    base=VideoTask,
    name="app.tasks.video_tasks.transcribe_video_task",
    max_retries=2,
)
def transcribe_video_task(self, clip_id: str, file_path: str) -> dict:
    """Dispatch to AI tasks queue for WhisperX transcription."""
    from app.tasks.ai_tasks import run_whisperx_task
    run_whisperx_task.apply_async(args=[clip_id, file_path], queue="ai")
    return {"clip_id": clip_id, "dispatched": True}
