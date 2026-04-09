"""Telegram polling script — run alongside the backend to receive messages locally."""
import asyncio
import httpx
import os
from dotenv import load_dotenv

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
API = f"https://api.telegram.org/bot{TOKEN}"
BACKEND = "http://localhost:8001"


async def poll():
    offset = 0
    print(f"Telegram polling started for bot {TOKEN[:10]}...")

    async with httpx.AsyncClient(timeout=60.0) as client:
        while True:
            try:
                resp = await client.get(f"{API}/getUpdates", params={"offset": offset, "timeout": 30})
                data = resp.json()

                for update in data.get("result", []):
                    offset = update["update_id"] + 1
                    message = update.get("message", {})
                    text = message.get("text", "")
                    chat_id = message.get("chat", {}).get("id", "")

                    if not text or not chat_id:
                        continue

                    print(f"Boss: {text}")

                    # Send to backend
                    result = await client.post(f"{BACKEND}/chat/", json={"message": text}, follow_redirects=True)
                    ceo_reply = result.json().get("message", "Error processing")

                    # Reply on Telegram
                    await client.post(f"{API}/sendMessage", json={
                        "chat_id": chat_id,
                        "text": ceo_reply
                    })
                    print(f"CEO: {ceo_reply}")

            except Exception as e:
                print(f"Error: {e}")
                await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(poll())
