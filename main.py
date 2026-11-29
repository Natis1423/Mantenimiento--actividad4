from typing import Any

from fastapi import FastAPI, HTTPException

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
def obtener_pedido(pedido_id: int):
    for pedido in PEDIDOS:
        if pedido["id"] == pedido_id:
            return pedido                    # lo encontramos: 200 OK

    # Si el for terminó y no lo encontró -> respondemos 404 (No encontrado)
    # "raise" lanza el error y la función termina aquí.
    raise HTTPException(status_code=404, detail=f"El pedido {pedido_id} no existe")