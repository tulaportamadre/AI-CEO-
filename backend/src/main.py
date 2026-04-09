from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from src.database import init_db, seed_agents
from src.routers import telegram, agents, tasks, chat, logs


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    await seed_agents()
    yield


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


@app.get("/health")
async def health():
    return {"status": "ok", "service": "agent-hub-ceo"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.main:app", host="0.0.0.0", port=8001, reload=True)
