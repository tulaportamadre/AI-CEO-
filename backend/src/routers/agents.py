import json
from fastapi import APIRouter
from src.database import get_db

router = APIRouter()


@router.get("/")
async def list_agents():
    db = await get_db()
    rows = await db.execute("SELECT * FROM agents ORDER BY created_at")
    agents = await rows.fetchall()
    await db.close()
    return [dict(a) for a in agents]


@router.get("/{agent_id}")
async def get_agent(agent_id: str):
    db = await get_db()
    row = await db.execute("SELECT * FROM agents WHERE id = ?", (agent_id,))
    agent = await row.fetchone()
    await db.close()
    if not agent:
        return {"error": "Agent not found"}
    return dict(agent)


@router.post("/")
async def register_agent(body: dict):
    db = await get_db()
    await db.execute(
        "INSERT OR REPLACE INTO agents (id, name, description, status, agent_type, api_url, capabilities) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (body["id"], body["name"], body.get("description", ""), "idle", body.get("agent_type", "general"),
         body.get("api_url"), json.dumps(body.get("capabilities", [])))
    )
    await db.commit()
    await db.close()
    return {"success": True, "id": body["id"]}


@router.patch("/{agent_id}/status")
async def update_agent_status(agent_id: str, body: dict):
    db = await get_db()
    await db.execute("UPDATE agents SET status = ? WHERE id = ?", (body["status"], agent_id))
    await db.commit()
    await db.close()
    return {"success": True}
