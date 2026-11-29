from typing import Any

from fastapi import FastAPI, HTTPException, Path

from estadisticas import calcular_resumen_pedidos

app = FastAPI(title="My FastAPI Application", description="This is a sample FastAPI application.", version="1.0.0")

PEDIDOS = [
    {"id": 1, "numero": "PED-0001", "cliente": "Hotel Central", "evento": "Cena de fin de año"},
    {"id": 2, "numero": "PED-0002", "cliente": "Club Social", "evento": "Matrimonio"},
    {"id": 3, "numero": "PED-0003", "cliente": "Hotel Central", "evento": "Congreso"},
]

@app.get("/")
def ruta_de_prueba():
    # Devolvemos un diccionario de Python y FastAPI lo convierte en JSON
    return {"mensaje": "¡Hola! La API está funcionando"}


@app.get("/resumen")
def obtener_resumen() -> dict[str, Any]:
    """Devuelve el resumen estadístico de los pedidos registrados."""
    return calcular_resumen_pedidos(PEDIDOS)


@app.get("/pedidos")
def listar_pedidos(numero: str | None = None):
    if numero is None:
        return PEDIDOS                       # sin filtro: todos

    # Con filtro: nos quedamos solo con los de ese numero
    resultado = []
    for pedido in PEDIDOS:
        if pedido["numero"] == numero:
            resultado.append(pedido)
    return resultado


@app.get("/pedidos/{pedido_id}")
def obtener_pedido(
    pedido_id: int = Path(..., gt=0, description="ID positivo del pedido"),
) -> dict[str, Any]:
    """Obtiene un pedido existente por su identificador."""
    for pedido in PEDIDOS:
        if pedido["id"] == pedido_id:
            return pedido

    raise HTTPException(
        status_code=404,
        detail=f"El pedido {pedido_id} no existe",
    )


@app.delete("/pedidos/{pedido_id}")
def eliminar_pedido(
    pedido_id: int = Path(..., gt=0, description="ID positivo del pedido"),
) -> dict[str, Any]:
    """Elimina un pedido existente por su identificador."""
    for indice, pedido in enumerate(PEDIDOS):
        if pedido["id"] == pedido_id:
            pedido_eliminado = PEDIDOS.pop(indice)
            return {
                "mensaje": f"Pedido {pedido_id} eliminado correctamente",
                "pedido_eliminado": pedido_eliminado,
            }

    raise HTTPException(
        status_code=404,
        detail=f"El pedido {pedido_id} no existe",
    )