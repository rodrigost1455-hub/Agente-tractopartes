"""
Cliente HTTP para conectar el agente con la API de Tractopartes.
Maneja autenticación JWT automática y reconexión.
"""

import requests
import os
from datetime import datetime, timedelta
from typing import Optional

API_URL  = os.getenv("TRACTOPARTES_API_URL", "https://tractopartes-production.up.railway.app")
USERNAME = os.getenv("TRACTOPARTES_USER", "agente_ia")
PASSWORD = os.getenv("TRACTOPARTES_PASS", "agente123")

_token        = None
_token_expiry = None


def _get_token() -> str:
    global _token, _token_expiry
    if _token and _token_expiry and datetime.utcnow() < _token_expiry:
        return _token
    r = requests.post(f"{API_URL}/auth/login",
                      json={"username": USERNAME, "password": PASSWORD}, timeout=10)
    r.raise_for_status()
    _token        = r.json()["access_token"]
    _token_expiry = datetime.utcnow() + timedelta(hours=23)
    return _token


def _headers() -> dict:
    return {"Authorization": f"Bearer {_get_token()}"}


# ─── PRODUCTOS ────────────────────────────────────────────────────────────────

def buscar_productos(query: str, solo_disponibles: bool = True) -> list:
    """Busca productos por nombre, SKU o marca."""
    params = {"buscar": query, "limit": 10}
    if solo_disponibles:
        params["solo_disponibles"] = "true"
    r = requests.get(f"{API_URL}/productos", headers=_headers(), params=params, timeout=10)
    return r.json() if r.status_code == 200 else []


def obtener_producto(producto_id: int) -> Optional[dict]:
    r = requests.get(f"{API_URL}/productos/{producto_id}", headers=_headers(), timeout=10)
    return r.json() if r.status_code == 200 else None


def buscar_por_sku(sku: str) -> Optional[dict]:
    r = requests.get(f"{API_URL}/productos/sku/{sku}", headers=_headers(), timeout=10)
    return r.json() if r.status_code == 200 else None


# ─── CLIENTES ─────────────────────────────────────────────────────────────────

def buscar_cliente(telefono: str) -> Optional[dict]:
    """Busca un cliente por su número de teléfono."""
    r = requests.get(f"{API_URL}/clientes", headers=_headers(),
                     params={"buscar": telefono}, timeout=10)
    if r.status_code == 200:
        clientes = r.json()
        return clientes[0] if clientes else None
    return None


def obtener_historial_cliente(cliente_id: int) -> dict:
    """Retorna el historial de compras de un cliente."""
    r = requests.get(f"{API_URL}/clientes/{cliente_id}/historial",
                     headers=_headers(), timeout=10)
    return r.json() if r.status_code == 200 else {}


def crear_cliente(nombre: str, telefono: str, empresa: str = None,
                  canal: str = "whatsapp") -> Optional[dict]:
    payload = {"nombre": nombre, "telefono": telefono,
               "empresa": empresa, "canal_preferido": canal}
    r = requests.post(f"{API_URL}/clientes", headers=_headers(),
                      json=payload, timeout=10)
    return r.json() if r.status_code == 201 else None


# ─── COTIZACIONES ─────────────────────────────────────────────────────────────

def crear_cotizacion(cliente_id: int, items: list) -> Optional[dict]:
    """
    items = [{"producto_id": 1, "cantidad": 2}, ...]
    """
    payload = {
        "cliente_id":   cliente_id,
        "detalles":     items,
        "generada_por": "agente_ia"
    }
    r = requests.post(f"{API_URL}/cotizaciones", headers=_headers(),
                      json=payload, timeout=10)
    return r.json() if r.status_code == 201 else None


def confirmar_venta(cotizacion_id: int) -> Optional[dict]:
    r = requests.post(f"{API_URL}/cotizaciones/{cotizacion_id}/convertir-venta",
                      headers=_headers(), timeout=10)
    return r.json() if r.status_code == 200 else None


# ─── ANALYTICS ────────────────────────────────────────────────────────────────

def productos_frecuentes_cliente(cliente_id: int) -> list:
    """Extrae los productos que más compra un cliente."""
    historial = obtener_historial_cliente(cliente_id)
    conteo = {}
    for compra in historial.get("historial", []):
        for p in compra.get("productos", []):
            nombre = p["nombre"]
            conteo[nombre] = conteo.get(nombre, 0) + p["cantidad"]
    return sorted(conteo.items(), key=lambda x: x[1], reverse=True)[:5]


def productos_sugeridos(query: str) -> list:
    """Sugiere productos complementarios basados en la búsqueda."""
    r = requests.get(f"{API_URL}/analytics/productos-juntos",
                     headers=_headers(), params={"limite": 20}, timeout=10)
    if r.status_code != 200:
        return []
    juntos = r.json()
    sugerencias = []
    for par in juntos:
        if query.lower() in par["producto_a"].lower():
            sugerencias.append(par["producto_b"])
        elif query.lower() in par["producto_b"].lower():
            sugerencias.append(par["producto_a"])
    return sugerencias[:3]


def top_productos(dias: int = 30) -> list:
    r = requests.get(f"{API_URL}/analytics/top-productos",
                     headers=_headers(), params={"dias": dias, "limite": 5}, timeout=10)
    return r.json() if r.status_code == 200 else []
