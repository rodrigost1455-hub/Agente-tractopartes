"""
Chat web en tiempo real usando WebSockets.
El frontend se conecta aquí para el chat embebido en tu sitio web.
"""

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse
import sys, os, json, uuid
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from agent.agente import AgenteTractopartes

router = APIRouter(prefix="/chat", tags=["Web Chat"])
agente = AgenteTractopartes()

# Guarda conexiones activas: {websocket_id: WebSocket}
conexiones_activas = {}


@router.websocket("/ws/{sesion_id}")
async def websocket_chat(websocket: WebSocket, sesion_id: str):
    """
    WebSocket para el chat web en tiempo real.
    El cliente web se conecta a: wss://tu-api.railway.app/chat/ws/{sesion_id}
    """
    await websocket.accept()
    conexiones_activas[sesion_id] = websocket
    print(f"🌐 Nueva conexión web: {sesion_id}")

    try:
        # Mensaje de bienvenida
        await websocket.send_json({
            "tipo": "bienvenida",
            "mensaje": "¡Hola! Soy el asesor de Tractopartes. ¿En qué te puedo ayudar?",
            "agente": True
        })

        while True:
            # Recibir mensaje del cliente
            data = await websocket.receive_text()
            payload = json.loads(data)
            mensaje  = payload.get("mensaje", "")
            telefono = payload.get("telefono", None)

            if not mensaje.strip():
                continue

            # Indicador de "escribiendo..."
            await websocket.send_json({"tipo": "escribiendo", "agente": True})

            # Procesar con el agente
            respuesta = agente.responder(mensaje, sesion_id, telefono)

            # Enviar respuesta
            await websocket.send_json({
                "tipo": "mensaje",
                "mensaje": respuesta,
                "agente": True,
                "sesion_id": sesion_id
            })

    except WebSocketDisconnect:
        print(f"🔌 Conexión cerrada: {sesion_id}")
        agente.limpiar_sesion(sesion_id)
        if sesion_id in conexiones_activas:
            del conexiones_activas[sesion_id]
    except Exception as e:
        print(f"❌ Error WebSocket {sesion_id}: {e}")
        await websocket.send_json({
            "tipo": "error",
            "mensaje": "Tuve un problema. ¿Puedes repetir tu mensaje?"
        })


@router.get("/demo", response_class=HTMLResponse)
async def chat_demo():
    """Página de demo del chat web. Visita /chat/demo para probarlo."""
    return HTMLResponse(content=CHAT_HTML)


# ─── HTML DEL WIDGET DE CHAT ──────────────────────────────────────────────────

CHAT_HTML = """
<!DOCTYPE html>
<html lang="es">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Tractopartes — Asesor Virtual</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: 'Segoe UI', sans-serif;
    background: #0f172a;
    display: flex; justify-content: center; align-items: center;
    min-height: 100vh;
  }
  .chat-container {
    width: 420px; height: 620px;
    background: #1e293b;
    border-radius: 16px;
    display: flex; flex-direction: column;
    box-shadow: 0 25px 60px rgba(0,0,0,0.5);
    overflow: hidden;
  }
  .chat-header {
    background: linear-gradient(135deg, #f97316, #ea580c);
    padding: 16px 20px;
    display: flex; align-items: center; gap: 12px;
  }
  .avatar {
    width: 42px; height: 42px; border-radius: 50%;
    background: rgba(255,255,255,0.2);
    display: flex; align-items: center; justify-content: center;
    font-size: 20px;
  }
  .header-info h3 { color: white; font-size: 16px; font-weight: 600; }
  .header-info span { color: rgba(255,255,255,0.8); font-size: 12px; }
  .status-dot {
    width: 8px; height: 8px; background: #4ade80;
    border-radius: 50%; margin-left: auto;
    box-shadow: 0 0 6px #4ade80;
  }
  .messages {
    flex: 1; overflow-y: auto; padding: 16px;
    display: flex; flex-direction: column; gap: 10px;
  }
  .messages::-webkit-scrollbar { width: 4px; }
  .messages::-webkit-scrollbar-thumb { background: #334155; border-radius: 2px; }
  .msg {
    max-width: 80%; padding: 10px 14px;
    border-radius: 12px; font-size: 14px; line-height: 1.5;
    animation: fadeIn 0.2s ease;
  }
  @keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }
  .msg.agente {
    background: #334155; color: #e2e8f0;
    border-bottom-left-radius: 3px; align-self: flex-start;
  }
  .msg.cliente {
    background: linear-gradient(135deg, #f97316, #ea580c);
    color: white; border-bottom-right-radius: 3px; align-self: flex-end;
  }
  .typing {
    display: flex; gap: 4px; padding: 12px 14px;
    background: #334155; border-radius: 12px; border-bottom-left-radius: 3px;
    align-self: flex-start; align-items: center;
  }
  .typing span {
    width: 7px; height: 7px; background: #94a3b8;
    border-radius: 50%; animation: bounce 1.4s infinite;
  }
  .typing span:nth-child(2) { animation-delay: 0.2s; }
  .typing span:nth-child(3) { animation-delay: 0.4s; }
  @keyframes bounce {
    0%, 60%, 100% { transform: translateY(0); }
    30% { transform: translateY(-6px); }
  }
  .input-area {
    padding: 12px 16px;
    background: #0f172a;
    display: flex; gap: 10px; align-items: center;
  }
  .input-area input {
    flex: 1; background: #1e293b; border: 1px solid #334155;
    color: #e2e8f0; padding: 10px 14px; border-radius: 24px;
    font-size: 14px; outline: none;
    transition: border-color 0.2s;
  }
  .input-area input:focus { border-color: #f97316; }
  .input-area input::placeholder { color: #64748b; }
  .send-btn {
    width: 40px; height: 40px; border-radius: 50%;
    background: linear-gradient(135deg, #f97316, #ea580c);
    border: none; cursor: pointer; color: white; font-size: 18px;
    display: flex; align-items: center; justify-content: center;
    transition: transform 0.1s;
  }
  .send-btn:hover { transform: scale(1.05); }
  .send-btn:active { transform: scale(0.95); }
</style>
</head>
<body>
<div class="chat-container">
  <div class="chat-header">
    <div class="avatar">🚛</div>
    <div class="header-info">
      <h3>Asesor Tractopartes</h3>
      <span>Refacciones para tractocamiones</span>
    </div>
    <div class="status-dot"></div>
  </div>
  <div class="messages" id="messages"></div>
  <div class="input-area">
    <input type="text" id="input" placeholder="Escribe tu consulta..." autocomplete="off"/>
    <button class="send-btn" onclick="enviar()">➤</button>
  </div>
</div>

<script>
const sesionId = 'web_' + Math.random().toString(36).substr(2, 9);
const API_URL  = window.location.origin;
let ws;

function conectar() {
  const wsUrl = API_URL.replace('https://', 'wss://').replace('http://', 'ws://');
  ws = new WebSocket(`${wsUrl}/chat/ws/${sesionId}`);

  ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    eliminarTyping();
    if (data.tipo === 'bienvenida' || data.tipo === 'mensaje') {
      agregarMensaje(data.mensaje, true);
    } else if (data.tipo === 'escribiendo') {
      mostrarTyping();
    }
  };

  ws.onclose = () => setTimeout(conectar, 3000);
}

function agregarMensaje(texto, esAgente) {
  const msgs = document.getElementById('messages');
  const div = document.createElement('div');
  div.className = `msg ${esAgente ? 'agente' : 'cliente'}`;
  div.innerText = texto;
  msgs.appendChild(div);
  msgs.scrollTop = msgs.scrollHeight;
}

let typingEl = null;
function mostrarTyping() {
  if (typingEl) return;
  const msgs = document.getElementById('messages');
  typingEl = document.createElement('div');
  typingEl.className = 'typing';
  typingEl.innerHTML = '<span></span><span></span><span></span>';
  msgs.appendChild(typingEl);
  msgs.scrollTop = msgs.scrollHeight;
}

function eliminarTyping() {
  if (typingEl) { typingEl.remove(); typingEl = null; }
}

function enviar() {
  const input = document.getElementById('input');
  const texto = input.value.trim();
  if (!texto || !ws || ws.readyState !== WebSocket.OPEN) return;

  agregarMensaje(texto, false);
  ws.send(JSON.stringify({ mensaje: texto }));
  input.value = '';
}

document.getElementById('input').addEventListener('keypress', (e) => {
  if (e.key === 'Enter') enviar();
});

conectar();
</script>
</body>
</html>
"""
