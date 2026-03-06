"""
Servicio del Agente de Ventas — Tractopartes
Se despliega como un servicio separado en Railway.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import os

from whatsapp.whatsapp_webhook import router as whatsapp_router
from webchat.webchat import router as webchat_router

app = FastAPI(
    title="Agente Tractopartes",
    description="Agente de ventas IA para WhatsApp y Web",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(whatsapp_router)
app.include_router(webchat_router)


@app.get("/")
def root():
    return {"agente": "Tractopartes IA", "canales": ["whatsapp", "web"], "estado": "activo"}


@app.get("/health")
def health():
    return {"status": "ok"}
