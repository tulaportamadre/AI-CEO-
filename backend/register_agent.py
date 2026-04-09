"""
Drop this into any agent folder and call register() on startup.
It tells the CEO hub that this agent exists and is ready for tasks.

Usage:
    from register_agent import register
    import asyncio
    asyncio.run(register())

Or at the top of your agent's main.py:
    import asyncio
    from register_agent import register
    asyncio.run(register(
        id="my-agent-id",
        name="My Agent",
        description="What this agent does",
        agent_type="general",
        api_url="http://localhost:8002",   # your agent's own server, or None
        capabilities=["do_thing_1", "do_thing_2"]
    ))
"""
import httpx

CEO_HUB = "http://localhost:8001"


async def register(
    id: str,
    name: str,
    description: str = "",
    agent_type: str = "general",
    api_url: str = None,
    capabilities: list = None,
):
    payload = {
        "id": id,
        "name": name,
        "description": description,
        "agent_type": agent_type,
        "api_url": api_url,
        "capabilities": capabilities or [],
    }
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(f"{CEO_HUB}/agents/", json=payload)
            if resp.status_code == 200:
                print(f"[Hub] Agent '{name}' registered successfully.")
            else:
                print(f"[Hub] Registration failed: {resp.text}")
    except Exception as e:
        print(f"[Hub] Could not reach CEO hub: {e}")
