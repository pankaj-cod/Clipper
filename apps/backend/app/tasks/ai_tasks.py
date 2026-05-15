"""
AI-related Celery tasks: WhisperX transcription, embedding generation.
"""
import structlog
from celery import Task

from app.workers.celery_app import celery_app

logger = structlog.get_logger(__name__)


class AITask(Task):
    abstract = True

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        logger.error("ai_task.failed", task_id=task_id, exc=str(exc))


@celery_app.task(
    bind=True,
    base=AITask,
    name="app.tasks.ai_tasks.run_whisperx_task",
    max_retries=2,
    default_retry_delay=60,
)
def run_whisperx_task(self, clip_id: str, file_path: str) -> dict:
    """
    Run WhisperX transcription on a video/audio file.
    Produces word-level timestamps and speaker diarization.
    """
    from app.services.ai.transcription import TranscriptionService

    logger.info("whisperx_task.start", clip_id=clip_id)
    try:
        service = TranscriptionService()
        result = service.transcribe(file_path)

        # Generate embeddings for each segment
        embed_segments_task.apply_async(
            args=[clip_id, result["segments"]],
            queue="ai",
        )
        return {"clip_id": clip_id, "segments": len(result["segments"])}
    except Exception as exc:
        logger.exception("whisperx_task.error", clip_id=clip_id)
        raise self.retry(exc=exc)


@celery_app.task(
    bind=True,
    base=AITask,
    name="app.tasks.ai_tasks.embed_segments_task",
    max_retries=2,
)
def embed_segments_task(self, clip_id: str, segments: list) -> dict:
    """
    Generate sentence-transformer embeddings for transcript segments
    and persist them to pgvector.
    """
    from app.services.ai.embeddings import EmbeddingService

    logger.info("embed_task.start", clip_id=clip_id, n=len(segments))
    try:
        service = EmbeddingService()
        service.embed_and_store(clip_id=clip_id, segments=segments)
        return {"clip_id": clip_id, "embedded": len(segments)}
    except Exception as exc:
        logger.exception("embed_task.error", clip_id=clip_id)
        raise self.retry(exc=exc)


@celery_app.task(
    bind=True,
    base=AITask,
    name="app.tasks.ai_tasks.run_ai_edit_task",
    max_retries=1,
)
def run_ai_edit_task(self, project_id: str, instruction: str, timeline: dict) -> dict:
    """
    Run LangGraph AI editing agent on a project timeline.
    """
    from app.services.ai.agent import ClipperAgent

    logger.info("ai_edit_task.start", project_id=project_id, instruction=instruction[:80])
    try:
        agent = ClipperAgent()
        result = agent.run(instruction=instruction, timeline=timeline)
        return {"project_id": project_id, "result": result}
    except Exception as exc:
        logger.exception("ai_edit_task.error", project_id=project_id)
        raise self.retry(exc=exc)
