from fastapi import APIRouter
from src.config import LLM_PROVIDER, CLAUDE_MODEL

router = APIRouter()

# In-memory state, initialized from .env
_settings = {
    "llm_provider": LLM_PROVIDER,
    "claude_model": CLAUDE_MODEL,
}


def get_current_provider() -> str:
    return _settings["llm_provider"]


@router.get("/")
async def get_settings():
    return _settings


@router.patch("/")
async def update_settings(body: dict):
    if "llm_provider" in body:
        if body["llm_provider"] not in ("ollama", "claude"):
            return {"error": "llm_provider must be 'ollama' or 'claude'"}
        _settings["llm_provider"] = body["llm_provider"]
    if "claude_model" in body:
        _settings["claude_model"] = body["claude_model"]
    return _settings
