"""
Webhook de WhatsApp usando Twilio.
Recibe mensajes y los pasa al agente de ventas.

Configuración en Twilio:
  URL del webhook: https://tu-dominio.railway.app/whatsapp/webhook
  Método: POST
"""

from fastapi import APIRouter, Form, Response
from twilio.twiml.messaging_response import MessagingResponse
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agent.agente import AgenteTractopartes

router  = APIRouter(prefix="/whatsapp", tags=["WhatsApp"])
agente  = AgenteTractopartes()


@router.post("/webhook")
async def whatsapp_webhook(
    Body: str = Form(...),          # Mensaje del cliente
    From: str = Form(...),          # Número de WhatsApp: "whatsapp:+521234567890"
    ProfileName: str = Form(None),  # Nombre del perfil de WhatsApp
):
    """
    Twilio envía los mensajes de WhatsApp aquí.
    Respondemos con TwiML (formato de Twilio).
    """
    # Limpiar el número de teléfono
    telefono  = From.replace("whatsapp:", "").strip()
    sesion_id = f"wa_{telefono}"

    print(f"📱 WhatsApp [{telefono}] ({ProfileName}): {Body}")

    # Obtener respuesta del agente
    respuesta = agente.responder(
        mensaje=Body,
        sesion_id=sesion_id,
        telefono=telefono
    )

    print(f"🤖 Agente → {telefono}: {respuesta[:100]}...")

    # Responder en formato TwiML (Twilio)
    twiml = MessagingResponse()
    twiml.message(respuesta)
    return Response(content=str(twiml), media_type="application/xml")


@router.post("/webhook-meta")
async def whatsapp_meta_webhook(payload: dict):
    """
    Webhook para Meta (WhatsApp Business API oficial).
    Alternativa a Twilio para mayor escala.
    """
    import httpx

    try:
        entry    = payload["entry"][0]
        changes  = entry["changes"][0]
        value    = changes["value"]
        messages = value.get("messages", [])

        if not messages:
            return {"status": "no_messages"}

        msg      = messages[0]
        telefono = msg["from"]
        texto    = msg.get("text", {}).get("body", "")
        msg_id   = msg["id"]

        if not texto:
            return {"status": "no_text"}

        sesion_id = f"meta_{telefono}"
        respuesta = agente.responder(texto, sesion_id, telefono)

        # Enviar respuesta via Meta API
        meta_token  = os.getenv("WHATSAPP_TOKEN")
        phone_id    = os.getenv("WHATSAPP_PHONE_ID")

        async with httpx.AsyncClient() as client:
            await client.post(
                f"https://graph.facebook.com/v18.0/{phone_id}/messages",
                headers={"Authorization": f"Bearer {meta_token}"},
                json={
                    "messaging_product": "whatsapp",
                    "to": telefono,
                    "text": {"body": respuesta}
                }
            )

        return {"status": "ok", "mensaje_id": msg_id}

    except Exception as e:
        return {"status": "error", "detail": str(e)}


@router.get("/webhook-meta")
async def verificar_webhook_meta(
    hub_mode: str = None,
    hub_verify_token: str = None,
    hub_challenge: str = None
):
    """Meta requiere verificar el webhook con un token."""
    VERIFY_TOKEN = os.getenv("META_VERIFY_TOKEN", "tractopartes2024")
    if hub_mode == "subscribe" and hub_verify_token == VERIFY_TOKEN:
        return Response(content=hub_challenge, media_type="text/plain")
    return Response(content="Forbidden", status_code=403)
