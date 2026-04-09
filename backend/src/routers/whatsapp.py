from fastapi import APIRouter, Request, Response
from twilio.rest import Client
from twilio.twiml.messaging_response import MessagingResponse
from src.config import TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_WHATSAPP_FROM, BOSS_WHATSAPP_NUMBER
from src.agents.ceo import ceo_agent
from src.database import get_db

router = APIRouter()

# In-memory conversation history (resets on restart — upgrade to DB if needed)
conversation_history: list[dict] = []


def send_whatsapp(to: str, body: str):
    client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
    client.messages.create(
        from_=TWILIO_WHATSAPP_FROM,
        to=to,
        body=body
    )


@router.post("/webhook")
async def whatsapp_webhook(request: Request):
    """Twilio sends incoming WhatsApp messages here."""
    form = await request.form()
    incoming_msg = form.get("Body", "").strip()
    from_number = form.get("From", "")

    if not incoming_msg:
        return Response(status_code=200)

    # Log the incoming message
    db = await get_db()
    await db.execute(
        "INSERT INTO messages (role, content) VALUES ('boss', ?)", (incoming_msg,)
    )
    await db.commit()
    await db.close()

    # Process with CEO agent
    result = await ceo_agent.process_message(incoming_msg, conversation_history.copy())

    # Save to conversation history
    conversation_history.append({"role": "user", "content": incoming_msg})
    conversation_history.append({"role": "assistant", "content": result["message"]})

    # Keep history manageable
    if len(conversation_history) > 40:
        conversation_history[:] = conversation_history[-20:]

    # Log CEO response
    db = await get_db()
    await db.execute(
        "INSERT INTO messages (role, content) VALUES ('ceo', ?)", (result["message"],)
    )
    await db.commit()
    await db.close()

    # Reply via Twilio
    resp = MessagingResponse()
    resp.message(result["message"])
    return Response(content=str(resp), media_type="application/xml")


@router.post("/send")
async def send_message_to_boss(body: dict):
    """Send a message to the boss from the dashboard."""
    message = body.get("message", "")
    if message:
        send_whatsapp(BOSS_WHATSAPP_NUMBER, message)
        db = await get_db()
        await db.execute(
            "INSERT INTO messages (role, content) VALUES ('ceo', ?)", (message,)
        )
        await db.commit()
        await db.close()
    return {"success": True}
