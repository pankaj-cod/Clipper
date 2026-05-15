"""
Sentence-transformer embedding service.
"""
from __future__ import annotations

import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)


class EmbeddingService:
    """
    Generates dense vector embeddings from text using sentence-transformers
    and persists them to pgvector via ClipSegment records.
    """

    _instance = None
    _model = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def _load(self):
        if self._model is None:
            from sentence_transformers import SentenceTransformer
            logger.info("embeddings.load_model", model=settings.SENTENCE_TRANSFORMER_MODEL)
            self._model = SentenceTransformer(settings.SENTENCE_TRANSFORMER_MODEL)

    def embed(self, texts: list[str]) -> list[list[float]]:
        self._load()
        embeddings = self._model.encode(texts, normalize_embeddings=True)
        return embeddings.tolist()

    def embed_and_store(self, clip_id: str, segments: list[dict]) -> None:
        """
        Takes transcript segments, generates embeddings, and persists
        ClipSegment records synchronously (called from a Celery worker).
        """
        import asyncio

        from sqlalchemy import select
        from sqlalchemy.ext.asyncio import AsyncSession

        texts = [seg.get("text", "") for seg in segments]
        if not texts:
            return

        vectors = self.embed(texts)

        # Use a synchronous DB call from the worker context
        async def _persist():
            from app.db.session import sessionmanager
            await sessionmanager.init()
            from app.models.models import ClipSegment
            async with sessionmanager.session() as session:
                for seg, vec in zip(segments, vectors):
                    obj = ClipSegment(
                        clip_id=clip_id,
                        start_time=seg.get("start", 0.0),
                        end_time=seg.get("end", 0.0),
                        text=seg.get("text", ""),
                        embedding=vec,
                        speaker=seg.get("speaker"),
                        confidence=seg.get("score"),
                    )
                    session.add(obj)

        asyncio.run(_persist())
        logger.info("embeddings.stored", clip_id=clip_id, n=len(segments))
