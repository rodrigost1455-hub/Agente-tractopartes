"""
Herramientas (Tools) de LangChain para el agente de ventas.
Cada tool es una función que el agente puede llamar autónomamente.
"""

from langchain.tools import tool
from tools.api_client import (
    buscar_productos, obtener_historial_cliente, crear_cotizacion,
    confirmar_venta, buscar_cliente, crear_cliente,
    productos_frecuentes_cliente, productos_sugeridos
)


@tool
def tool_buscar_producto(query: str) -> str:
    """
    Busca productos en el inventario por nombre, marca o modelo.
    Úsala cuando el cliente pregunte por una pieza específica.
    Input: nombre del producto, marca, o tipo de pieza.
    """
    productos = buscar_productos(query)
    if not productos:
        return f"No encontré productos disponibles para '{query}' en este momento."

    resultado = f"Encontré {len(productos)} producto(s) para '{query}':\n\n"
    for p in productos[:5]:
        stock_texto = f"{p['stock']} en stock" if p['stock'] > 0 else "SIN STOCK"
        resultado += (
            f"• {p['nombre']}\n"
            f"  SKU: {p['sku']} | Precio: ${p['precio']:,.2f} MXN | {stock_texto}\n\n"
        )
    return resultado


@tool
def tool_historial_cliente(cliente_id: int) -> str:
    """
    Obtiene el historial de compras de un cliente.
    Úsala para recordar qué ha comprado antes y personalizar la atención.
    Input: ID del cliente (número entero).
    """
    historial = obtener_historial_cliente(cliente_id)
    if not historial or not historial.get("historial"):
        return "Este cliente no tiene compras anteriores registradas."

    cliente = historial.get("cliente", {})
    compras = historial["historial"][:5]

    resultado = f"Historial de {cliente.get('nombre', 'cliente')}:\n\n"
    for c in compras:
        resultado += f"📦 Compra del {str(c['fecha'])[:10]} — ${c['total']:,.2f}\n"
        for p in c["productos"]:
            resultado += f"   • {p['nombre']} x{p['cantidad']}\n"
        resultado += "\n"

    frecuentes = productos_frecuentes_cliente(cliente_id)
    if frecuentes:
        resultado += "🔁 Sus piezas más frecuentes:\n"
        for nombre, qty in frecuentes:
            resultado += f"   • {nombre} ({qty} unidades en total)\n"

    return resultado


@tool
def tool_generar_cotizacion(cliente_id: int, producto_id: int, cantidad: int) -> str:
    """
    Genera una cotización formal para un cliente.
    Úsala cuando el cliente quiera precio o confirmación de compra.
    Input: cliente_id, producto_id, cantidad (todos números enteros).
    """
    items = [{"producto_id": producto_id, "cantidad": cantidad}]
    cotizacion = crear_cotizacion(cliente_id, items)

    if not cotizacion:
        return "No pude generar la cotización. Verifica que el producto tenga stock suficiente."

    detalles = cotizacion.get("detalles", [])
    resultado = f"✅ *Cotización #{cotizacion['id']}* generada:\n\n"
    for d in detalles:
        resultado += (
            f"• {d['nombre_producto']}\n"
            f"  Cantidad: {d['cantidad']} | Precio unitario: ${d['precio']:,.2f}\n"
            f"  Subtotal: ${d['subtotal']:,.2f}\n\n"
        )
    resultado += f"💰 *TOTAL: ${cotizacion['total']:,.2f} MXN*\n"
    resultado += f"📅 Válida hasta: {str(cotizacion.get('fecha_vencimiento', ''))[:10]}\n\n"
    resultado += f"¿Confirmas el pedido? Responde SÍ para proceder. (cotizacion_id: {cotizacion['id']})"
    return resultado


@tool
def tool_confirmar_venta(cotizacion_id: int) -> str:
    """
    Convierte una cotización aceptada en venta real y descuenta el inventario.
    Úsala SOLO cuando el cliente confirme explícitamente que quiere comprar.
    Input: cotizacion_id (número entero).
    """
    resultado = confirmar_venta(cotizacion_id)
    if not resultado:
        return "No pude confirmar la venta. La cotización puede haber vencido o el stock cambió."

    return (
        f"🎉 *¡Venta confirmada!*\n\n"
        f"Venta #{resultado.get('venta_id')} registrada.\n"
        f"El inventario ha sido actualizado.\n\n"
        f"¿Necesitas algo más? Estoy para servirte."
    )


@tool
def tool_buscar_cliente_por_telefono(telefono: str) -> str:
    """
    Busca un cliente por su número de teléfono.
    Úsala al inicio de cada conversación para identificar al cliente.
    Input: número de teléfono con o sin formato.
    """
    cliente = buscar_cliente(telefono)
    if not cliente:
        return f"CLIENTE_NO_ENCONTRADO:{telefono}"

    return (
        f"CLIENTE_ENCONTRADO\n"
        f"ID: {cliente['id']}\n"
        f"Nombre: {cliente['nombre']}\n"
        f"Empresa: {cliente.get('empresa', 'N/A')}\n"
        f"Compras totales: ${cliente.get('total_compras', 0):,.2f}\n"
        f"Número de pedidos: {cliente.get('num_ventas', 0)}"
    )


@tool
def tool_sugerir_productos(producto_nombre: str) -> str:
    """
    Sugiere productos complementarios basados en lo que el cliente busca.
    Úsala para hacer cross-selling cuando el cliente ya seleccionó un producto.
    Input: nombre del producto que el cliente quiere comprar.
    """
    sugerencias = productos_sugeridos(producto_nombre)
    if not sugerencias:
        return ""

    resultado = f"💡 Los clientes que compran *{producto_nombre}* también suelen llevar:\n"
    for s in sugerencias:
        resultado += f"   • {s}\n"
    return resultado
