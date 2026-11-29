from typing import Annotated

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, StringConstraints

app = FastAPI(
    title="My FastAPI Application",
    description="This is a sample FastAPI application.",
    version="1.0.0",
)
from typing import Any

from fastapi import FastAPI, HTTPException, Path

from estadisticas import calcular_resumen_pedidos

app = FastAPI(title="My FastAPI Application", description="This is a sample FastAPI application.", version="1.0.0")

PEDIDOS = [
    {
        "id": 1,
        "numero": "PED-0001",
        "cliente": "Hotel Central",
        "evento": "Cena de fin de año",
    },
    {
        "id": 2,
        "numero": "PED-0002",
        "cliente": "Club Social",
        "evento": "Matrimonio",
    },
    {
        "id": 3,
        "numero": "PED-0003",
        "cliente": "Hotel Central",
        "evento": "Congreso",
    },
]

# Texto obligatorio: se quitan los espacios de los extremos y no puede
# quedar vacío ("" o "   " son rechazados con 422).
TextoNoVacio = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1)
]


class PedidoEntrada(BaseModel):
    """Datos que envía el cliente para crear o actualizar un pedido."""

    numero: TextoNoVacio
    cliente: TextoNoVacio
    evento: TextoNoVacio


def siguiente_id():
    """Devuelve el máximo id existente + 1, o 1 si no hay pedidos."""
    if not PEDIDOS:
        return 1
    return max(pedido["id"] for pedido in PEDIDOS) + 1


def existe_numero(numero, excluir_id=None):
    """Indica si ya hay un pedido con ese número.

    Si se indica excluir_id, se ignora ese pedido (útil al actualizar).
    """
    return any(
        pedido["numero"] == numero and pedido["id"] != excluir_id
        for pedido in PEDIDOS
    )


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


@app.post("/pedidos", status_code=status.HTTP_201_CREATED)
def crear_pedido(datos: PedidoEntrada):
    # HU1: no se permiten dos pedidos con el mismo numero -> 409 Conflict
    if existe_numero(datos.numero):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe un pedido con el numero {datos.numero}",
        )

    nuevo_pedido = {"id": siguiente_id(), **datos.model_dump()}
    PEDIDOS.append(nuevo_pedido)
    return nuevo_pedido                      # 201 Created


# IMPORTANTE: esta ruta va ANTES de /pedidos/{pedido_id}; si no, FastAPI
# intentaría interpretar "buscar" como un pedido_id.
@app.get("/pedidos/buscar")
def buscar_pedidos(cliente: str | None = None, evento: str | None = None):
    # HU3: coincidencia parcial sin distinguir mayúsculas/minúsculas.
    # Los filtros son opcionales y se pueden combinar; sin filtros se
    # devuelven todos. Si nada coincide se devuelve [] con 200 OK.
    resultado = PEDIDOS
    if cliente:
        texto = cliente.strip().casefold()
        resultado = [
            p for p in resultado if texto in p["cliente"].casefold()
        ]
    if evento:
        texto = evento.strip().casefold()
        resultado = [
            p for p in resultado if texto in p["evento"].casefold()
        ]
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

    # Si el for terminó y no lo encontró -> respondemos 404 (No encontrado)
    # "raise" lanza el error y la función termina aquí.
    raise HTTPException(
        status_code=404, detail=f"El pedido {pedido_id} no existe"
    )


@app.put("/pedidos/{pedido_id}")
def actualizar_pedido(pedido_id: int, datos: PedidoEntrada):
    # HU2: buscamos el pedido; si no existe -> 404 Not Found
    pedido = next((p for p in PEDIDOS if p["id"] == pedido_id), None)
    if pedido is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"El pedido {pedido_id} no existe",
        )

    # El nuevo numero no puede pertenecer a OTRO pedido -> 409 Conflict
    if existe_numero(datos.numero, excluir_id=pedido_id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe otro pedido con el numero {datos.numero}",
        )

    pedido.update(datos.model_dump())
    return pedido                            # 200 OK
    raise HTTPException(
        status_code=404,
        detail=f"El pedido {pedido_id} no existe",
    )
