from fastapi import APIRouter
from src.agents.ceo import ceo_agent
from src.database import get_db

router = APIRouter()

# Dashboard conversation history (separate from WhatsApp)
dashboard_history: list[dict] = []


@router.post("/")
async def chat_with_ceo(body: dict):
    """Chat with the CEO agent from the dashboard."""
    message = body.get("message", "")
    if not message:
        return {"error": "No message provided"}

    result = await ceo_agent.process_message(message, dashboard_history.copy())

    dashboard_history.append({"role": "user", "content": message})
    dashboard_history.append({"role": "assistant", "content": result["message"]})

    if len(dashboard_history) > 40:
        dashboard_history[:] = dashboard_history[-20:]

    # Log messages
    db = await get_db()
    await db.execute("INSERT INTO messages (role, content) VALUES ('boss', ?)", (message,))
    await db.execute("INSERT INTO messages (role, content) VALUES ('ceo', ?)", (result["message"],))
    await db.commit()
    await db.close()

    return result


@router.get("/history")
async def get_chat_history():
    db = await get_db()
    rows = await db.execute("SELECT * FROM messages ORDER BY created_at DESC LIMIT 50")
    messages = await rows.fetchall()
    await db.close()
    return [dict(m) for m in reversed(messages)]
