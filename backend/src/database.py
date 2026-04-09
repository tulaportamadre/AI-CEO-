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
    db = await get_db()
    existing = await db.execute("SELECT COUNT(*) FROM agents")
    count = (await existing.fetchone())[0]
    if count == 0:
        agents = [
            ("web-designer", "Web Designer", "Creates pixel-perfect websites inspired by world-class design systems", "idle", "builder", None,
             json.dumps(["build_website", "design_landing_page", "create_dashboard", "redesign_page"])),
            ("business-scraper", "Business Scraper", "Scrapes business data from Google, LinkedIn, Facebook and enriches leads", "idle", "scraper", "http://localhost:8000",
             json.dumps(["scrape_google", "scrape_linkedin", "scrape_facebook", "enrich_leads", "analyze_business", "generate_report"])),
        ]
        await db.executemany(
            "INSERT INTO agents (id, name, description, status, agent_type, api_url, capabilities) VALUES (?, ?, ?, ?, ?, ?, ?)",
            agents
        )
        await db.commit()
    await db.close()
