import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
BOSS_TELEGRAM_CHAT_ID = os.getenv("BOSS_TELEGRAM_CHAT_ID", "")
SCRAPER_API_URL = os.getenv("SCRAPER_API_URL", "http://localhost:8000")
DATABASE_PATH = os.getenv("DATABASE_PATH", "agent_hub.db")
