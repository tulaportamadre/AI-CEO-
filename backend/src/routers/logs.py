from fastapi import APIRouter
from src.database import get_db

router = APIRouter()


@router.get("/")
async def get_logs(agent_id: str = None, limit: int = 50):
    db = await get_db()
    if agent_id:
        rows = await db.execute(
            "SELECT * FROM logs WHERE agent_id = ? ORDER BY created_at DESC LIMIT ?",
            (agent_id, limit)
        )
    else:
        rows = await db.execute(
            "SELECT * FROM logs ORDER BY created_at DESC LIMIT ?", (limit,)
        )
    logs = await rows.fetchall()
    await db.close()
    return [dict(l) for l in logs]
