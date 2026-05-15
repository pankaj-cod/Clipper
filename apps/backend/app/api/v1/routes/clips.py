"""Clips routes."""
from typing import List
from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from app.core.dependencies import CurrentUserId, DBSession
from app.models.models import Clip

router = APIRouter()


@router.get("/{project_id}", response_model=List[dict])
async def list_clips(project_id: str, db: DBSession, user_id: CurrentUserId):
    result = await db.execute(select(Clip).where(Clip.project_id == project_id))
    clips = result.scalars().all()
    return [
        {
            "id": c.id,
            "filename": c.original_filename,
            "duration": c.duration,
            "status": c.status,
            "thumbnail_path": c.thumbnail_path,
            "width": c.width,
            "height": c.height,
            "fps": c.fps,
            "created_at": c.created_at.isoformat(),
        }
        for c in clips
    ]


@router.delete("/{clip_id}", status_code=204)
async def delete_clip(clip_id: str, db: DBSession, user_id: CurrentUserId):
    result = await db.execute(select(Clip).where(Clip.id == clip_id))
    clip = result.scalar_one_or_none()
    if not clip:
        raise HTTPException(status_code=404, detail="Clip not found")
    await db.delete(clip)
