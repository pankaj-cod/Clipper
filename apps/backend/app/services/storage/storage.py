"""
Storage service — abstracts local disk and S3 backends.
"""
from __future__ import annotations

from pathlib import Path

import structlog

from app.core.config import settings

logger = structlog.get_logger(__name__)


class StorageService:
    """Unified storage abstraction for local and S3 backends."""

    def __init__(self):
        self.backend = settings.STORAGE_BACKEND

    # ── Write ─────────────────────────────────────────────────

    async def save(self, data: bytes, key: str) -> str:
        """Persist bytes to storage and return a public-accessible URL/path."""
        if self.backend == "s3":
            return await self._s3_put(data, key)
        return await self._local_put(data, key)

    async def _local_put(self, data: bytes, key: str) -> str:
        import aiofiles
        dest = Path(settings.LOCAL_UPLOAD_DIR) / key
        dest.parent.mkdir(parents=True, exist_ok=True)
        async with aiofiles.open(dest, "wb") as f:
            await f.write(data)
        logger.info("storage.local.saved", key=key, size=len(data))
        return str(dest)

    async def _s3_put(self, data: bytes, key: str) -> str:
        import boto3
        s3 = boto3.client(
            "s3",
            aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
            aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
            region_name=settings.AWS_S3_REGION,
        )
        s3.put_object(Bucket=settings.AWS_S3_BUCKET, Key=key, Body=data)
        url = f"https://{settings.AWS_S3_BUCKET}.s3.{settings.AWS_S3_REGION}.amazonaws.com/{key}"
        logger.info("storage.s3.saved", key=key, url=url)
        return url

    # ── Read ──────────────────────────────────────────────────

    async def get_url(self, key: str, expires_in: int = 3600) -> str:
        """Return a presigned URL (S3) or local path."""
        if self.backend == "s3":
            import boto3
            s3 = boto3.client(
                "s3",
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_S3_REGION,
            )
            return s3.generate_presigned_url(
                "get_object",
                Params={"Bucket": settings.AWS_S3_BUCKET, "Key": key},
                ExpiresIn=expires_in,
            )
        return f"/files/{key}"

    # ── Delete ────────────────────────────────────────────────

    async def delete(self, key: str) -> None:
        if self.backend == "s3":
            import boto3
            s3 = boto3.client(
                "s3",
                aws_access_key_id=settings.AWS_ACCESS_KEY_ID,
                aws_secret_access_key=settings.AWS_SECRET_ACCESS_KEY,
                region_name=settings.AWS_S3_REGION,
            )
            s3.delete_object(Bucket=settings.AWS_S3_BUCKET, Key=key)
        else:
            dest = Path(settings.LOCAL_UPLOAD_DIR) / key
            dest.unlink(missing_ok=True)
        logger.info("storage.deleted", key=key)


# Singleton
storage = StorageService()
