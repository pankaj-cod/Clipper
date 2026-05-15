"""Timeline routes — get/save project timeline."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from app.core.dependencies import CurrentUserId, DBSession
from app.models.models import Timeline

router = APIRouter()


class TimelineSave(BaseModel):
    data: dict


@router.get("/{project_id}")
async def get_timeline(project_id: str, db: DBSession, user_id: CurrentUserId):
    result = await db.execute(select(Timeline).where(Timeline.project_id == project_id))
    tl = result.scalar_one_or_none()
    if not tl:
        return {"project_id": project_id, "data": {}, "version": 0}
    return {"project_id": project_id, "data": tl.data, "version": tl.version}


@router.put("/{project_id}")
async def save_timeline(project_id: str, payload: TimelineSave, db: DBSession, user_id: CurrentUserId):
    result = await db.execute(select(Timeline).where(Timeline.project_id == project_id))
    tl = result.scalar_one_or_none()
    if tl:
        tl.data = payload.data
        tl.version += 1
    else:
        tl = Timeline(project_id=project_id, data=payload.data, version=1)
        db.add(tl)
    await db.flush()
    return {"project_id": project_id, "version": tl.version}
