"""
AI routes: semantic search, AI edit commands.
"""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, text

from app.core.dependencies import CurrentUserId, DBSession
from app.services.ai.embeddings import EmbeddingService

router = APIRouter()


class SearchRequest(BaseModel):
    query: str
    project_id: str
    top_k: int = 10


class AIEditRequest(BaseModel):
    project_id: str
    instruction: str
    timeline: dict


@router.post("/search")
async def semantic_search(payload: SearchRequest, db: DBSession, user_id: CurrentUserId):
    """
    Semantic search over transcript segments using pgvector cosine similarity.
    """
    service = EmbeddingService()
    query_vec = service.embed([payload.query])[0]
    query_vec_str = "[" + ",".join(str(x) for x in query_vec) + "]"

    sql = text("""
        SELECT
            cs.id,
            cs.clip_id,
            cs.start_time,
            cs.end_time,
            cs.text,
            cs.speaker,
            1 - (cs.embedding <=> :query_vec::vector) AS score
        FROM clip_segments cs
        JOIN clips c ON c.id = cs.clip_id
        WHERE c.project_id = :project_id
        ORDER BY cs.embedding <=> :query_vec::vector
        LIMIT :top_k
    """)

    result = await db.execute(
        sql,
        {
            "query_vec": query_vec_str,
            "project_id": payload.project_id,
            "top_k": payload.top_k,
        },
    )
    rows = result.mappings().all()
    return {"results": [dict(r) for r in rows]}


@router.post("/edit")
async def ai_edit(payload: AIEditRequest, db: DBSession, user_id: CurrentUserId):
    """
    Dispatch an AI edit command to LangGraph agent via Celery.
    """
    from app.tasks.ai_tasks import run_ai_edit_task
    task = run_ai_edit_task.apply_async(
        args=[payload.project_id, payload.instruction, payload.timeline],
        queue="ai",
    )
    return {"task_id": task.id, "status": "queued"}
