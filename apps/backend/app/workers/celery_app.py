"""
Celery application factory.
"""
from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "clipper",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=[
        "app.tasks.video_tasks",
        "app.tasks.ai_tasks",
    ],
)

celery_app.conf.update(
    # Serialization
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    # Timezone
    timezone="UTC",
    enable_utc=True,
    # Task settings
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_reject_on_worker_lost=True,
    # Result expiry
    result_expires=86400,  # 24h
    # Queues
    task_queues={
        "default": {"exchange": "default", "routing_key": "default"},
        "video":   {"exchange": "video",   "routing_key": "video"},
        "ai":      {"exchange": "ai",      "routing_key": "ai"},
    },
    task_default_queue="default",
    task_routes={
        "app.tasks.video_tasks.*": {"queue": "video"},
        "app.tasks.ai_tasks.*":    {"queue": "ai"},
    },
    # Beat schedule
    beat_schedule={},
)
