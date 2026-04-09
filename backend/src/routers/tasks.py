from fastapi import APIRouter
from src.database import get_db

router = APIRouter()


@router.get("/")
async def list_tasks(status: str = None, agent_id: str = None):
    db = await get_db()
    query = "SELECT * FROM tasks"
    params = []
    conditions = []

    if status:
        conditions.append("status = ?")
        params.append(status)
    if agent_id:
        conditions.append("agent_id = ?")
        params.append(agent_id)

    if conditions:
        query += " WHERE " + " AND ".join(conditions)

    query += " ORDER BY created_at DESC"
    rows = await db.execute(query, params)
    tasks = await rows.fetchall()
    await db.close()
    return [dict(t) for t in tasks]


@router.get("/{task_id}")
async def get_task(task_id: int):
    db = await get_db()
    row = await db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
    task = await row.fetchone()
    await db.close()
    if not task:
        return {"error": "Task not found"}
    return dict(task)


@router.post("/")
async def create_task(body: dict):
    db = await get_db()
    cursor = await db.execute(
        "INSERT INTO tasks (agent_id, title, description, status, priority, source) VALUES (?, ?, ?, 'pending', ?, ?)",
        (body.get("agent_id"), body["title"], body.get("description", ""),
         body.get("priority", "normal"), body.get("source", "dashboard"))
    )
    await db.commit()
    task_id = cursor.lastrowid
    await db.close()
    return {"success": True, "id": task_id}


@router.patch("/{task_id}")
async def update_task(task_id: int, body: dict):
    db = await get_db()
    fields = []
    params = []
    for key in ["status", "result", "agent_id", "started_at", "completed_at"]:
        if key in body:
            fields.append(f"{key} = ?")
            params.append(body[key])

    if fields:
        params.append(task_id)
        await db.execute(f"UPDATE tasks SET {', '.join(fields)} WHERE id = ?", params)
        await db.commit()
    await db.close()
    return {"success": True}
