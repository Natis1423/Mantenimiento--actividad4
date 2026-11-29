"""Funciones auxiliares para el resumen estadístico de pedidos."""

from typing import Any


def calcular_resumen_pedidos(
    pedidos: list[dict[str, Any]],
) -> dict[str, Any]:
    """Calcula métricas generales a partir de la lista de pedidos."""
    pedidos_por_cliente: dict[str, int] = {}
    eventos_unicos: set[str] = set()

    for pedido in pedidos:
        cliente = str(pedido.get("cliente", "")).strip()
        if cliente:
            pedidos_por_cliente[cliente] = (
                pedidos_por_cliente.get(cliente, 0) + 1
            )

        evento = str(pedido.get("evento", "")).strip()
        if evento:
            eventos_unicos.add(evento)

    return {
        "total_pedidos": len(pedidos),
        "total_clientes": len(pedidos_por_cliente),
        "pedidos_por_cliente": pedidos_por_cliente,
        "eventos_registrados": sorted(eventos_unicos),
    }