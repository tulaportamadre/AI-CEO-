import asyncio
import httpx
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from src.database import init_db, seed_agents
from src.routers import telegram, agents, tasks, chat, logs
from src.routers import settings
from src.config import TELEGRAM_BOT_TOKEN
from src.agents.web_developer import web_developer_loop

TELEGRAM_API = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}"
BACKEND = "http://localhost:8001"

_polling_task = None
_web_dev_task = None


async def telegram_polling():
    offset = 0
    print(f"[Telegram] Polling started...")
    async with httpx.AsyncClient(timeout=60.0) as client:
        while True:
            try:
                resp = await client.get(
                    f"{TELEGRAM_API}/getUpdates",
                    params={"offset": offset, "timeout": 30}
                )
                data = resp.json()

                for update in data.get("result", []):
                    offset = update["update_id"] + 1
                    message = update.get("message", {})
                    text = message.get("text", "")
                    chat_id = message.get("chat", {}).get("id", "")

                    if not text or not chat_id:
                        continue

                    print(f"[Telegram] Boss: {text}")

                    result = await client.post(
                        f"{BACKEND}/chat/",
                        json={"message": text},
                        follow_redirects=True
                    )
                    ceo_reply = result.json().get("message", "Error processing")

                    await client.post(f"{TELEGRAM_API}/sendMessage", json={
                        "chat_id": chat_id,
                        "text": ceo_reply
                    })
                    print(f"[Telegram] CEO: {ceo_reply}")

            except asyncio.CancelledError:
                print("[Telegram] Polling stopped.")
                break
            except Exception as e:
                print(f"[Telegram] Error: {e}")
                await asyncio.sleep(5)


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _polling_task, _web_dev_task
    await init_db()
    await seed_agents()
    if TELEGRAM_BOT_TOKEN:
        _polling_task = asyncio.create_task(telegram_polling())
    else:
        print("[Telegram] No token set — polling disabled.")
    _web_dev_task = asyncio.create_task(web_developer_loop())
    yield
    for t in [_polling_task, _web_dev_task]:
        if t:
            t.cancel()
            try:
                await t
            except asyncio.CancelledError:
                pass


app = FastAPI(title="Agent Hub - CEO", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(telegram.router, prefix="/telegram", tags=["telegram"])
app.include_router(agents.router, prefix="/agents", tags=["agents"])
app.include_router(tasks.router, prefix="/tasks", tags=["tasks"])
app.include_router(chat.router, prefix="/chat", tags=["chat"])
app.include_router(logs.router, prefix="/logs", tags=["logs"])
app.include_router(settings.router, prefix="/settings", tags=["settings"])


@app.get("/health")
async def health():
    return {"status": "ok", "service": "agent-hub-ceo"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.main:app", host="0.0.0.0", port=8001, reload=True)
