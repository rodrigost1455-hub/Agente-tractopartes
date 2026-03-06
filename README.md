# 🤖 Agente de Ventas IA — Tractopartes

Agente autónomo de ventas para WhatsApp y Web. Consulta inventario, genera cotizaciones y registra ventas en tiempo real.

---

## 🏗️ Arquitectura Completa

```
┌─────────────────────────────────────────────────────────────────────┐
│                        CLIENTES                                     │
│   WhatsApp (Twilio/Meta)          Chat Web (WebSocket)              │
└──────────┬────────────────────────────────────┬─────────────────────┘
           │ POST /whatsapp/webhook              │ wss://.../chat/ws
           ▼                                     ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    AGENTE DE VENTAS IA                              │
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │               LangChain + GPT-4o-mini                       │   │
│  │                                                             │   │
│  │  System Prompt (personalidad vendedor)                      │   │
│  │  Memoria por sesión (recuerda la conversación)              │   │
│  │  Tools (funciones que puede llamar)                         │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
│  TOOLS DISPONIBLES:                                                 │
│  • tool_buscar_producto       → GET /productos?buscar=              │
│  • tool_historial_cliente     → GET /clientes/{id}/historial        │
│  • tool_generar_cotizacion    → POST /cotizaciones                  │
│  • tool_confirmar_venta       → POST /cotizaciones/{id}/convertir   │
│  • tool_buscar_cliente        → GET /clientes?buscar={telefono}     │
│  • tool_sugerir_productos     → GET /analytics/productos-juntos     │
└──────────────────────────────────┬──────────────────────────────────┘
                                   │ HTTP + JWT
                                   ▼
┌─────────────────────────────────────────────────────────────────────┐
│              TRACTOPARTES API (tu backend en Railway)               │
│                  FastAPI + PostgreSQL                               │
└─────────────────────────────────────────────────────────────────────┘
```

---

## 🔄 Flujo de Ventas del Agente

```
Cliente escribe mensaje
        │
        ▼
¿Está registrado?
   │         │
  SÍ         NO
   │         └─→ Pedir nombre y registrar
   │
   ▼
Cargar historial
(qué compra normalmente)
        │
        ▼
¿Qué necesita?
   │
   ├─→ Consulta de producto → Buscar en inventario → Responder disponibilidad/precio
   │
   ├─→ Quiere precio → Generar cotización → Enviar total formal
   │
   ├─→ Confirma compra → Registrar venta → Descontar stock → Confirmación
   │
   └─→ Sugerir productos complementarios (cross-selling)
```

---

## 📁 Estructura del Proyecto

```
agente-tractopartes/
├── main.py                          ← Punto de entrada FastAPI
├── requirements.txt
├── .env.example
├── agent/
│   └── agente.py                    ← Lógica principal del agente + memoria
├── tools/
│   ├── api_client.py                ← Conexión con la API de Tractopartes
│   └── agent_tools.py               ← Tools de LangChain
├── whatsapp/
│   └── whatsapp_webhook.py          ← Webhook Twilio + Meta API
└── webchat/
    └── webchat.py                   ← WebSocket + widget HTML
```

---

## 🚀 Despliegue en Railway (Servicio Separado)

### Paso 1 — Crear nuevo servicio en Railway

1. En tu proyecto Railway → **"+ New"** → **"GitHub Repo"**
2. Sube este código a un repo nuevo (ej: `tractopartes-agente`)
3. Railway detecta Python automáticamente

### Paso 2 — Variables de entorno en Railway

```
TRACTOPARTES_API_URL  = https://tractopartes-production.up.railway.app
TRACTOPARTES_USER     = agente_ia
TRACTOPARTES_PASS     = agente123
OPENAI_API_KEY        = sk-...
```

### Paso 3 — Procfile

```
web: uvicorn main:app --host 0.0.0.0 --port $PORT
```

---

## 📱 Configurar WhatsApp con Twilio (Opción más fácil)

### Paso 1 — Crear cuenta Twilio
1. Ir a [twilio.com](https://twilio.com) → crear cuenta gratis
2. Ir a **Messaging** → **Try WhatsApp**
3. Te dan un número sandbox para pruebas: `+1 415 523 8886`

### Paso 2 — Configurar webhook
1. En Twilio Console → **Messaging** → **Settings** → **WhatsApp sandbox settings**
2. En **"When a message comes in"** poner:
```
https://tu-agente.railway.app/whatsapp/webhook
```
3. Método: **HTTP POST**

### Paso 3 — Probar
Envía un WhatsApp al número de Twilio con el código que te dan.
Escribe cualquier mensaje y el agente responderá.

---

## 🌐 Integrar el Chat Web en tu Sitio

Agrega este código HTML donde quieras el botón de chat:

```html
<!-- Widget de chat — pegar antes de </body> -->
<script>
(function() {
  const btn = document.createElement('div');
  btn.innerHTML = '🚛';
  btn.style.cssText = `
    position: fixed; bottom: 24px; right: 24px;
    width: 60px; height: 60px; border-radius: 50%;
    background: linear-gradient(135deg, #f97316, #ea580c);
    display: flex; align-items: center; justify-content: center;
    font-size: 28px; cursor: pointer; z-index: 9999;
    box-shadow: 0 4px 20px rgba(249,115,22,0.4);
    transition: transform 0.2s;
  `;
  btn.onmouseenter = () => btn.style.transform = 'scale(1.1)';
  btn.onmouseleave = () => btn.style.transform = 'scale(1)';
  
  const iframe = document.createElement('iframe');
  iframe.src = 'https://tu-agente.railway.app/chat/demo';
  iframe.style.cssText = `
    position: fixed; bottom: 96px; right: 24px;
    width: 420px; height: 620px; border: none;
    border-radius: 16px; z-index: 9998;
    box-shadow: 0 25px 60px rgba(0,0,0,0.3);
    display: none;
  `;
  
  btn.onclick = () => {
    iframe.style.display = iframe.style.display === 'none' ? 'block' : 'none';
  };
  
  document.body.appendChild(btn);
  document.body.appendChild(iframe);
})();
</script>
```

---

## 🧠 Cómo Funciona la Memoria

Cada cliente tiene su propia sesión de memoria:

```python
# sesion_id es único por cliente
# WhatsApp: "wa_+521234567890"
# Web:      "web_abc123xyz"

agente.responder(
    mensaje   = "Necesito filtros de aceite",
    sesion_id = "wa_+521234567890",
    telefono  = "+521234567890"
)
```

La memoria guarda el historial de la conversación en RAM. En Fase 3, migrar a Redis para persistencia entre reinicios del servidor.

---

## 💡 Ejemplos de Conversación

### Conversación 1 — Cliente frecuente
```
Cliente:  "Oye, necesito las balatas de siempre"
Agente:   🔍 [busca cliente por teléfono]
          📋 [carga historial]
          "Hola Carlos! Veo que normalmente llevas las Balatas 4515 Fleetrite
           para tu Freightliner. ¿Quieres las mismas?
           Las tenemos disponibles a $618.79 MXN c/u."

Cliente:  "Sí, dame 4"
Agente:   📋 [genera cotización]
          "Cotización #1245:
           • Balata 4515 Fleetrite x4 — $2,475.16 MXN
           Total: $2,475.16 MXN
           ¿Confirmas el pedido?"

Cliente:  "Sí, va"
Agente:   ✅ [registra venta, descuenta stock]
          "¡Listo! Venta #89 confirmada.
           ¿Necesitas algo más?"
```

### Conversación 2 — Cliente nuevo
```
Cliente:  "Tienes filtros de aire para Kenworth T680?"
Agente:   🔍 [busca por teléfono — no encontrado]
          🔍 [busca en inventario "filtros aire kenworth"]
          "Sí, tenemos disponibles:
           • Filtro de aire Fleetguard — $1,200.00 MXN (12 en stock)
           • Filtro aire Kenworth OEM  — $980.00 MXN (5 en stock)
           ¿Cuál te interesa y qué cantidad necesitas?"

Cliente:  "El Fleetguard, 2 piezas"
Agente:   "Para generarte la cotización, ¿me das tu nombre?"

Cliente:  "Pedro Ramírez, taller La Unión"
Agente:   👤 [registra cliente nuevo]
          📋 [genera cotización]
          "Cotización #1246 para Pedro Ramírez:
           • Filtro aire Fleetguard x2 — $2,400.00 MXN
           ¿Confirmamos?"
```

---

## 📊 Datos que Registra para Analytics

Cada interacción queda en la tabla `registro_agente`:

| Campo | Ejemplo |
|-------|---------|
| canal | "whatsapp" |
| intencion | "consulta_inventario" |
| accion_tomada | "cotizacion_generada:1245" |
| mensaje_usuario | "Necesito filtros kenworth" |
| tokens_usados | 423 |

Esto alimenta los dashboards de:
- Productos más consultados (demanda)
- Tasa de conversión (consultas → ventas)
- Horarios de mayor actividad
- Publicaciones estratégicas en Mercado Libre

---

## 💰 Costo Estimado de Operación

| Volumen | Costo OpenAI (GPT-4o-mini) |
|---------|---------------------------|
| 100 conversaciones/día | ~$3 USD/mes |
| 500 conversaciones/día | ~$15 USD/mes |
| 2,000 conversaciones/día | ~$60 USD/mes |

GPT-4o-mini es 10x más barato que GPT-4 con calidad suficiente para ventas.
