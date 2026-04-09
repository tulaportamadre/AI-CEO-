import aiosqlite
import json
from datetime import datetime
from src.config import DATABASE_PATH


async def get_db():
    db = await aiosqlite.connect(DATABASE_PATH)
    db.row_factory = aiosqlite.Row
    return db


async def init_db():
    db = await get_db()
    await db.executescript("""
        CREATE TABLE IF NOT EXISTS agents (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'idle',
            agent_type TEXT NOT NULL,
            api_url TEXT,
            capabilities TEXT,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id TEXT,
            title TEXT NOT NULL,
            description TEXT,
            status TEXT DEFAULT 'pending',
            priority TEXT DEFAULT 'normal',
            result TEXT,
            source TEXT DEFAULT 'dashboard',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            started_at TEXT,
            completed_at TEXT,
            FOREIGN KEY (agent_id) REFERENCES agents(id)
        );

        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            task_id INTEGER,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (task_id) REFERENCES tasks(id)
        );

        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            agent_id TEXT,
            task_id INTEGER,
            level TEXT DEFAULT 'info',
            message TEXT NOT NULL,
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (agent_id) REFERENCES agents(id),
            FOREIGN KEY (task_id) REFERENCES tasks(id)
        );
    """)
    await db.commit()
    await db.close()


async def seed_agents():
    """
    Add YOUR agents here. Each entry is a tuple:
    (id, name, description, status, agent_type, api_url, capabilities_list)

    - id: unique slug, e.g. "my-agent"
    - agent_type: "builder" | "scraper" | "analyst" | "general" | whatever you want
    - api_url: if the agent has its own server, put the URL; otherwise None
    - capabilities: list of strings describing what it can do (used by the CEO to assign tasks)

    These are inserted with INSERT OR IGNORE, so editing an existing agent here won't
    overwrite data already in the DB — delete agent_hub.db once to force a full reseed.
    """
    MY_AGENTS = [
        (
            "web-developer",
            "Web Developer",
            "Builds pixel-perfect websites and landing pages inspired by world-class design systems (Apple, Stripe, Tesla, Linear, etc.)",
            "idle", "builder", None,
            json.dumps(["build_website", "design_landing_page", "create_dashboard", "redesign_page", "create_portfolio", "build_ecommerce"])
        ),
        (
            "ai-google-maps-scraper",
            "AI Google Maps Scraper",
            "Scrapes businesses from Google Maps, enriches leads, sends outreach via email/WhatsApp, and builds web presence for clients",
            "idle", "scraper", "http://localhost:8000",
            json.dumps(["scrape_google_maps", "search_businesses", "enrich_leads", "analyze_business", "send_email_outreach", "send_whatsapp_outreach", "generate_report", "auto_scrape", "web_builder"])
        ),
        # ── ADD YOUR AGENTS BELOW ──────────────────────────────────────────────
        # (
        #     "my-agent-id",
        #     "My Agent Name",
        #     "What this agent does",
        #     "idle", "general", None,
        #     json.dumps(["capability_1", "capability_2"])
        # ),
        # ──────────────────────────────────────────────────────────────────────
    ]

    db = await get_db()
    await db.executemany(
        "INSERT OR IGNORE INTO agents (id, name, description, status, agent_type, api_url, capabilities) VALUES (?, ?, ?, ?, ?, ?, ?)",
        MY_AGENTS
    )
    await db.commit()
    await db.close()
