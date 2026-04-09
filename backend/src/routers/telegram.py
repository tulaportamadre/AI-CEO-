import httpx
from fastapi import APIRouter, Request
from src.config import TELEGRAM_BOT_TOKEN, BOSS_TELEGRAM_CHAT_ID
from src.agents.ceo import ceo_agent
from src.database import get_db

router = APIRouter()
conversation_history: list[dict] = []

TELEGRAM_API = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"


async def send_telegram(chat_id: str, text: str):
    async with httpx.AsyncClient() as client:
        await client.post(f"{TELEGRAM_API}/sendMessage", json={
            "chat_id": chat_id,
            "text": text,
            "parse_mode": "Markdown"
        })


@router.post("/webhook")
async def telegram_webhook(request: Request):
    data = await request.json()
    message = data.get("message", {})
    text = message.get("text", "").strip()
    chat_id = str(message.get("chat", {}).get("id", ""))

    if not text or not chat_id:
        return {"ok": True}

    # Log incoming
    db = await get_db()
    await db.execute("INSERT INTO messages (role, content) VALUES ('boss', ?)", (text,))
    await db.commit()
    await db.close()

    # Process with CEO
    result = await ceo_agent.process_message(text, conversation_history.copy())

    conversation_history.append({"role": "user", "content": text})
    conversation_history.append({"role": "assistant", "content": result["message"]})
    if len(conversation_history) > 40:
        conversation_history[:] = conversation_history[-20:]

    # Log and reply
    db = await get_db()
    await db.execute("INSERT INTO messages (role, content) VALUES ('ceo', ?)", (result["message"],))
    await db.commit()
    await db.close()

    await send_telegram(chat_id, result["message"])
    return {"ok": True}
