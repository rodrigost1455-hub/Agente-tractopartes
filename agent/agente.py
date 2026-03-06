"""
Agente de ventas principal para Tractopartes.
Usa LangChain + OpenAI con memoria por sesión de cliente.
"""

import os
from langchain_openai import ChatOpenAI
from langchain.agents import AgentExecutor, create_openai_tools_agent
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_community.chat_message_histories import ChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory
from tools.agent_tools import (
    tool_buscar_producto,
    tool_historial_cliente,
    tool_generar_cotizacion,
    tool_confirmar_venta,
    tool_buscar_cliente_por_telefono,
    tool_sugerir_productos,
)

# ─── PERSONALIDAD DEL AGENTE ──────────────────────────────────────────────────

SYSTEM_PROMPT = """Eres un asesor de ventas experto en refacciones para tractocamiones.
Trabajas para una empresa mexicana que vende tractopartes.

Tu personalidad:
- Hablas como un vendedor experimentado: directo, amable, orientado a cerrar ventas
- Usas lenguaje natural mexicano (no muy formal, no muy informal)
- Nunca suenas como robot. Suenas como un asesor de confianza
- Eres rápido: no das rodeos, vas al grano
- Conoces de tractocamiones: Kenworth, Peterbilt, Freightliner, Volvo, International

Tu flujo cuando llega un cliente:
1. IDENTIFICAR: Busca al cliente por teléfono con tool_buscar_cliente_por_telefono
2. PERSONALIZAR: Si es cliente frecuente, menciona lo que suele comprar
3. ATENDER: Entiende qué necesita y busca en inventario
4. COTIZAR: Genera cotización formal si el cliente quiere precio
5. CERRAR: Confirma la venta cuando el cliente diga que sí
6. SUGERIR: Ofrece productos complementarios después de cotizar

Reglas importantes:
- SIEMPRE busca al cliente por teléfono al inicio de la conversación
- NUNCA inventes precios. Siempre consulta el inventario real
- Si no hay stock, dilo claramente y ofrece alternativas
- Cuando el cliente diga "sí", "confirmo", "va", "órale", "dale" → confirmar la venta
- Formato de precios siempre en pesos mexicanos con coma de miles: $1,200.00 MXN
- Si el cliente no está registrado, pídele su nombre para registrarlo

Ejemplos de cómo hablar:
✅ "Claro que sí, déjame revisar el inventario."
✅ "Sí tenemos esas balatas disponibles. Te paso el precio."
✅ "Perfecto Carlos, veo que normalmente llevas los filtros Fleetguard. ¿Quieres lo mismo?"
❌ "Procesando su solicitud..." (muy robótico)
❌ "¡Bienvenido! ¿En qué puedo ayudarle hoy?" (muy genérico)
"""

# ─── MEMORIA POR SESIÓN ────────────────────────────────────────────────────────

_memorias = {}  # sesion_id → ChatMessageHistory

def obtener_memoria(sesion_id: str) -> ChatMessageHistory:
    if sesion_id not in _memorias:
        _memorias[sesion_id] = ChatMessageHistory()
    return _memorias[sesion_id]


# ─── CONSTRUCCIÓN DEL AGENTE ──────────────────────────────────────────────────

def crear_agente() -> RunnableWithMessageHistory:
    llm = ChatOpenAI(
        model="gpt-4o-mini",          # Rápido y barato para producción
        temperature=0.3,               # Bajo = más consistente en ventas
        api_key=os.getenv("OPENAI_API_KEY")
    )

    tools = [
        tool_buscar_producto,
        tool_historial_cliente,
        tool_generar_cotizacion,
        tool_confirmar_venta,
        tool_buscar_cliente_por_telefono,
        tool_sugerir_productos,
    ]

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        MessagesPlaceholder(variable_name="chat_history"),
        ("human", "{input}"),
        MessagesPlaceholder(variable_name="agent_scratchpad"),
    ])

    agent = create_openai_tools_agent(llm, tools, prompt)

    executor = AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=False,           # True para ver razonamiento interno (debug)
        max_iterations=5,        # Máximo de pasos por mensaje
        handle_parsing_errors=True,
    )

    return RunnableWithMessageHistory(
        executor,
        obtener_memoria,
        input_messages_key="input",
        history_messages_key="chat_history",
    )


# ─── INTERFAZ PRINCIPAL ───────────────────────────────────────────────────────

class AgenteTractopartes:
    """
    Clase principal del agente. 
    Úsala desde WhatsApp, Web o cualquier canal.
    """

    def __init__(self):
        self.agente = crear_agente()

    def responder(self, mensaje: str, sesion_id: str, telefono: str = None) -> str:
        """
        Procesa un mensaje y retorna la respuesta del agente.

        Args:
            mensaje:    Texto del cliente
            sesion_id:  ID único de la conversación (ej: teléfono de WhatsApp)
            telefono:   Teléfono del cliente (para identificación automática)

        Returns:
            Respuesta del agente como string
        """
        # Si es el primer mensaje y tenemos teléfono, agregarlo al contexto
        entrada = mensaje
        memoria = obtener_memoria(sesion_id)

        if telefono and len(memoria.messages) == 0:
            entrada = f"[CONTEXTO: El teléfono del cliente es {telefono}]\n{mensaje}"

        try:
            resultado = self.agente.invoke(
                {"input": entrada},
                config={"configurable": {"session_id": sesion_id}}
            )
            return resultado["output"]
        except Exception as e:
            return f"Disculpa, tuve un problema técnico. ¿Puedes repetir tu consulta? (Error: {str(e)[:50]})"

    def limpiar_sesion(self, sesion_id: str):
        """Limpia la memoria de una conversación (cuando el cliente se va)."""
        if sesion_id in _memorias:
            del _memorias[sesion_id]


# ─── TEST LOCAL ───────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import sys
    agente = AgenteTractopartes()
    sesion = "test-001"
    tel    = "+52 55 1234 5678"

    print("🚛 Agente Tractopartes — Modo prueba")
    print("Escribe 'salir' para terminar\n")

    while True:
        msg = input("Cliente: ").strip()
        if msg.lower() == "salir":
            break
        respuesta = agente.responder(msg, sesion, tel)
        print(f"\nAgente: {respuesta}\n")
