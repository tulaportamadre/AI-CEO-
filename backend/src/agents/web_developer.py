"""
Web Developer Agent — Execution Layer

Polls the CEO hub database for tasks assigned to 'web-developer',
calls the AI SERVICE web builder to generate the site, then updates
the task with the result and download link.
"""
import asyncio
import httpx
import logging
from src.database import get_db

logger = logging.getLogger(__name__)

WEB_BUILDER_API = "http://localhost:8000/web-builder"
POLL_INTERVAL = 5  # seconds


def _extract_language(text: str) -> str:
    """Detect language hint from task text."""
    text_lower = text.lower()
    if any(w in text_lower for w in ["english", "inglés", "ingles", "in english"]):
        return "en"
    if any(w in text_lower for w in ["french", "français", "francés"]):
        return "fr"
    # Default to Spanish (user's primary language)
    return "es"


def _extract_reference_url(text: str) -> str:
    """Pull any URL mentioned in the task description."""
    import re
    urls = re.findall(r'https?://[^\s,)]+', text)
    # Skip web builder / CEO hub internal URLs
    for url in urls:
        if "localhost" not in url:
            return url
    return ""


async def _execute_task(task: dict):
    task_id = task["id"]
    title = task["title"] or ""
    description = task["description"] or ""
    full_text = f"{title}. {description}"

    # Mark as in_progress
    db = await get_db()
    await db.execute(
        "UPDATE tasks SET status = 'in_progress', started_at = CURRENT_TIMESTAMP WHERE id = ?",
        (task_id,)
    )
    await db.execute(
        "UPDATE agents SET status = 'working' WHERE id = 'web-developer'"
    )
    await db.execute(
        "INSERT INTO logs (agent_id, task_id, level, message) VALUES ('web-developer', ?, 'info', ?)",
        (task_id, f"Starting website generation for: {title}")
    )
    await db.commit()
    await db.close()

    logger.info(f"[Web Developer] Executing task #{task_id}: {title}")

    try:
        payload = {
            "prompt": full_text,
            "language": _extract_language(full_text),
            "business_type": title,
            "reference_url": _extract_reference_url(full_text),
        }

        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(f"{WEB_BUILDER_API}/generate", json=payload)
            resp.raise_for_status()
            data = resp.json()

        site_id = data["id"]
        pages = data["pages"]
        preview_url = f"http://localhost:8000/web-builder/preview/{site_id}/index.html"
        download_url = f"http://localhost:8000/web-builder/download/{site_id}"

        result = (
            f"Website generated successfully!\n"
            f"Pages: {', '.join(pages)}\n"
            f"Preview: {preview_url}\n"
            f"Download ZIP: {download_url}"
        )

        db = await get_db()
        await db.execute(
            "UPDATE tasks SET status = 'completed', result = ?, completed_at = CURRENT_TIMESTAMP WHERE id = ?",
            (result, task_id)
        )
        await db.execute(
            "UPDATE agents SET status = 'idle' WHERE id = 'web-developer'"
        )
        await db.execute(
            "INSERT INTO logs (agent_id, task_id, level, message) VALUES ('web-developer', ?, 'info', ?)",
            (task_id, f"Website ready: {preview_url}")
        )
        await db.commit()
        await db.close()
        logger.info(f"[Web Developer] Task #{task_id} completed. Site: {site_id}")

    except Exception as e:
        error_msg = str(e)
        logger.error(f"[Web Developer] Task #{task_id} failed: {error_msg}")

        db = await get_db()
        await db.execute(
            "UPDATE tasks SET status = 'failed', result = ?, completed_at = CURRENT_TIMESTAMP WHERE id = ?",
            (f"Error: {error_msg}", task_id)
        )
        await db.execute(
            "UPDATE agents SET status = 'idle' WHERE id = 'web-developer'"
        )
        await db.execute(
            "INSERT INTO logs (agent_id, task_id, level, message) VALUES ('web-developer', ?, 'error', ?)",
            (task_id, f"Task failed: {error_msg}")
        )
        await db.commit()
        await db.close()


async def web_developer_loop():
    """Background loop — polls for pending web-developer tasks and executes them."""
    logger.info("[Web Developer] Execution layer started, polling for tasks...")

    while True:
        try:
            db = await get_db()
            row = await db.execute(
                "SELECT id, title, description FROM tasks WHERE agent_id = 'web-developer' AND status = 'pending' ORDER BY id ASC LIMIT 1"
            )
            task = await row.fetchone()
            await db.close()

            if task:
                await _execute_task(dict(task))

        except asyncio.CancelledError:
            logger.info("[Web Developer] Execution layer stopped.")
            break
        except Exception as e:
            logger.error(f"[Web Developer] Polling error: {e}")

        await asyncio.sleep(POLL_INTERVAL)
