import os
from dotenv import load_dotenv

load_dotenv()

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID", "")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN", "")
TWILIO_WHATSAPP_FROM = os.getenv("TWILIO_WHATSAPP_FROM", "whatsapp:+14155238886")
BOSS_WHATSAPP_NUMBER = os.getenv("BOSS_WHATSAPP_NUMBER", "")
SCRAPER_API_URL = os.getenv("SCRAPER_API_URL", "http://localhost:8000")
DATABASE_PATH = os.getenv("DATABASE_PATH", "agent_hub.db")
