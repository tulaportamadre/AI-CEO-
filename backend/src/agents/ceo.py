import json
import anthropic
from datetime import datetime
from src.config import ANTHROPIC_API_KEY
from src.database import get_db

CEO_SYSTEM_PROMPT = """You are the CEO Agent — the central brain of an AI agent ecosystem. Your boss communicates with you via WhatsApp and the dashboard.

You manage these agents:
1. **Web Designer** (id: web-designer) — Creates pixel-perfect websites using world-class design systems (Stripe, Apple, Tesla, Linear, etc.). Capabilities: build_website, design_landing_page, create_dashboard, redesign_page.
2. **Business Scraper** (id: business-scraper) — Scrapes business data from Google, LinkedIn, Facebook. Enriches leads with analysis. Capabilities: scrape_google, scrape_linkedin, scrape_facebook, enrich_leads, analyze_business, generate_report.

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
            "agent_id": "web-designer or business-scraper",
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

Be concise, professional but friendly. You work for the boss — be helpful, proactive, and smart about delegating work."""


class CEOAgent:
    def __init__(self):
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    async def process_message(self, user_message: str, conversation_history: list = None) -> dict:
        messages = conversation_history or []
        messages.append({"role": "user", "content": user_message})

        # Get current agent statuses for context
        context = await self._get_context()

        system = CEO_SYSTEM_PROMPT + f"\n\nCurrent system status:\n{context}"

        response = self.client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=1024,
            system=system,
            messages=messages[-20:]  # Keep last 20 messages for context
        )

        raw = response.content[0].text

        try:
            # Try to parse JSON from the response
            if "```json" in raw:
                raw = raw.split("```json")[1].split("```")[0].strip()
            elif "```" in raw:
                raw = raw.split("```")[1].split("```")[0].strip()
            result = json.loads(raw)
        except json.JSONDecodeError:
            result = {"message": raw, "actions": []}

        # Execute any actions
        for action in result.get("actions", []):
            if action.get("type") == "assign_task":
                await self._create_task(action)

        return result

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
        # Update agent status
        await db.execute("UPDATE agents SET status = 'working' WHERE id = ?", (action["agent_id"],))
        await db.commit()

        # Log it
        await db.execute(
            "INSERT INTO logs (agent_id, level, message) VALUES (?, 'info', ?)",
            (action["agent_id"], f"CEO assigned task: {action['title']}")
        )
        await db.commit()
        await db.close()


ceo_agent = CEOAgent()
