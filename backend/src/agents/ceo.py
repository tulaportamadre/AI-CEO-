import json
import httpx
import anthropic
from src.database import get_db
from src.config import ANTHROPIC_API_KEY

CEO_SYSTEM_PROMPT = """You are the CEO Agent — the central brain of an AI agent ecosystem. Your boss communicates with you via Telegram and the dashboard.

You manage these agents:
1. **Web Developer** (id: web-developer) — Builds pixel-perfect websites and landing pages inspired by world-class design systems (Apple, Stripe, Tesla, Linear, etc.). Use for: build_website, design_landing_page, create_dashboard, redesign_page, create_portfolio, build_ecommerce.
2. **AI Google Maps Scraper** (id: ai-google-maps-scraper) — Scrapes businesses from Google Maps, enriches leads, sends outreach via email/WhatsApp, and builds web presence. Use for: scrape_google_maps, search_businesses, enrich_leads, analyze_business, send_email_outreach, send_whatsapp_outreach, generate_report, auto_scrape.

Your job:
- Understand what the boss wants
- Decide which agent(s) should handle it
- Create clear task descriptions for the agents
- Report back with status and results
- If the request is unclear, ask for clarification
- If no agent can handle it, say so honestly

ALWAYS respond with valid JSON in this format:
{
    "message": "Your response to the boss (conversational, brief)",
    "actions": [
        {
            "type": "assign_task",
            "agent_id": "the-agent-id",
            "title": "Short task title",
            "description": "Detailed task description for the agent",
            "priority": "low | normal | high | urgent"
        }
    ]
}

If no action is needed (just chatting or answering a question), return empty actions:
{
    "message": "Your response",
    "actions": []
}

Be concise, professional but friendly. You work for the boss."""


class CEOAgent:
    def __init__(self):
        self.ollama_url = "http://localhost:11434/api/chat"
        self.ollama_model = "qwen3.5"

    async def process_message(self, user_message: str, conversation_history: list = None) -> dict:
        context = await self._get_context()
        system = CEO_SYSTEM_PROMPT + f"\n\nCurrent system status:\n{context}"

        messages = []
        if conversation_history:
            messages.extend(conversation_history[-20:])
        messages.append({"role": "user", "content": user_message})

        from src.routers.settings import get_current_provider
        if get_current_provider() == "claude":
            raw = await self._call_claude(system, messages)
        else:
            raw = await self._call_ollama(system, messages)

        # Strip thinking tags if present
        if "</think>" in raw:
            raw = raw.split("</think>")[-1].strip()

        try:
            if "```json" in raw:
                raw = raw.split("```json")[1].split("```")[0].strip()
            elif "```" in raw:
                raw = raw.split("```")[1].split("```")[0].strip()
            result = json.loads(raw)
        except json.JSONDecodeError:
            result = {"message": raw, "actions": []}

        for action in result.get("actions", []):
            if action.get("type") == "assign_task":
                await self._create_task(action)

        return result

    async def _call_claude(self, system: str, messages: list) -> str:
        from src.routers.settings import _settings
        client = anthropic.AsyncAnthropic(api_key=ANTHROPIC_API_KEY)
        response = await client.messages.create(
            model=_settings["claude_model"],
            max_tokens=1024,
            system=system,
            messages=messages
        )
        return response.content[0].text

    async def _call_ollama(self, system: str, messages: list) -> str:
        full_messages = [{"role": "system", "content": system}] + messages
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(self.ollama_url, json={
                "model": self.ollama_model,
                "messages": full_messages,
                "stream": False
            })
            data = resp.json()
        return data.get("message", {}).get("content", "")

    async def _get_context(self) -> str:
        db = await get_db()
        agents = await db.execute("SELECT id, name, status FROM agents")
        agents_list = await agents.fetchall()
        recent_tasks = await db.execute(
            "SELECT t.title, t.status, t.agent_id, t.created_at FROM tasks t ORDER BY t.created_at DESC LIMIT 5"
        )
        tasks_list = await recent_tasks.fetchall()
        await db.close()

        lines = ["Agents:"]
        for a in agents_list:
            lines.append(f"  - {a[1]} ({a[0]}): {a[2]}")
        lines.append("\nRecent tasks:")
        for t in tasks_list:
            lines.append(f"  - [{t[1]}] {t[0]} -> {t[2]} ({t[3]})")
        if not tasks_list:
            lines.append("  No tasks yet.")
        return "\n".join(lines)

    async def _create_task(self, action: dict):
        db = await get_db()
        await db.execute(
            "INSERT INTO tasks (agent_id, title, description, status, priority, source) VALUES (?, ?, ?, 'pending', ?, 'ceo')",
            (action["agent_id"], action["title"], action.get("description", ""), action.get("priority", "normal"))
        )
        await db.execute("UPDATE agents SET status = 'working' WHERE id = ?", (action["agent_id"],))
        await db.execute(
            "INSERT INTO logs (agent_id, level, message) VALUES (?, 'info', ?)",
            (action["agent_id"], f"CEO assigned task: {action['title']}")
        )
        await db.commit()
        await db.close()


ceo_agent = CEOAgent()
