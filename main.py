from contextlib import asynccontextmanager
from typing import Annotated, Any

from fastapi import Depends, FastAPI, HTTPException, Path, status
from pydantic import BaseModel, StringConstraints
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from database import PedidoDB, get_db, init_db
from estadisticas import calcular_resumen_pedidos


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Crea la tabla y carga los datos iniciales al arrancar."""
    init_db()
    yield


app = FastAPI(
    title="My FastAPI Application",
    description="This is a sample FastAPI application.",
    version="1.0.0",
    lifespan=lifespan,
)

SesionDB = Annotated[Session, Depends(get_db)]

# Texto obligatorio: se quitan los espacios de los extremos y no puede
# quedar vacio ("" o "   " son rechazados con 422).
TextoNoVacio = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1)
]


class PedidoEntrada(BaseModel):
    """Datos que envia el cliente para crear o actualizar un pedido."""

    numero: TextoNoVacio
    cliente: TextoNoVacio
    evento: TextoNoVacio


def pedido_a_dict(pedido: PedidoDB) -> dict[str, Any]:
    """Convierte un registro ORM al diccionario que expone la API."""
    return {
        "id": pedido.id,
        "numero": pedido.numero,
        "cliente": pedido.cliente,
        "evento": pedido.evento,
    }


def listar_todos(db: Session) -> list[dict[str, Any]]:
    """Devuelve todos los pedidos ordenados por id."""
    consulta = select(PedidoDB).order_by(PedidoDB.id)
    return [pedido_a_dict(p) for p in db.scalars(consulta)]


def existe_numero(db: Session, numero: str, excluir_id=None) -> bool:
    """Indica si ya hay un pedido con ese numero.

    Si se indica excluir_id, se ignora ese pedido (util al actualizar).
    """
    consulta = select(PedidoDB.id).where(PedidoDB.numero == numero)
    if excluir_id is not None:
        consulta = consulta.where(PedidoDB.id != excluir_id)
    return db.scalar(consulta) is not None


@app.get("/")
def ruta_de_prueba():
    # Devolvemos un diccionario de Python y FastAPI lo convierte en JSON
    return {"mensaje": "¡Hola! La API está funcionando"}


@app.get("/resumen")
def obtener_resumen(db: SesionDB) -> dict[str, Any]:
    """Devuelve el resumen estadistico de los pedidos registrados."""
    return calcular_resumen_pedidos(listar_todos(db))


@app.get("/pedidos")
def listar_pedidos(db: SesionDB, numero: str | None = None):
    if numero is None:
        return listar_todos(db)              # sin filtro: todos

    consulta = select(PedidoDB).where(PedidoDB.numero == numero)
    return [pedido_a_dict(p) for p in db.scalars(consulta)]


@app.post("/pedidos", status_code=status.HTTP_201_CREATED)
def crear_pedido(datos: PedidoEntrada, db: SesionDB):
    # HU1: no se permiten dos pedidos con el mismo numero -> 409 Conflict
    detalle = f"Ya existe un pedido con el numero {datos.numero}"
    if existe_numero(db, datos.numero):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=detalle
        )

    nuevo_pedido = PedidoDB(**datos.model_dump())
    db.add(nuevo_pedido)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=detalle
        )
    db.refresh(nuevo_pedido)
    return pedido_a_dict(nuevo_pedido)       # 201 Created


# IMPORTANTE: esta ruta va ANTES de /pedidos/{pedido_id}; si no, FastAPI
# intentaria interpretar "buscar" como un pedido_id.
@app.get("/pedidos/buscar")
def buscar_pedidos(
    db: SesionDB,
    cliente: str | None = None,
    evento: str | None = None,
):
    # HU3: coincidencia parcial sin distinguir mayusculas/minusculas.
    # Los filtros son opcionales y se pueden combinar; sin filtros se
    # devuelven todos. Si nada coincide se devuelve [] con 200 OK.
    resultado = listar_todos(db)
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
    db: SesionDB,
    pedido_id: int = Path(..., gt=0, description="ID positivo del pedido"),
) -> dict[str, Any]:
    """Obtiene un pedido existente por su identificador."""
    pedido = db.get(PedidoDB, pedido_id)
    if pedido is None:
        raise HTTPException(
            status_code=404,
            detail=f"El pedido {pedido_id} no existe",
        )
    return pedido_a_dict(pedido)


@app.delete("/pedidos/{pedido_id}")
def eliminar_pedido(
    db: SesionDB,
    pedido_id: int = Path(..., gt=0, description="ID positivo del pedido"),
) -> dict[str, Any]:
    """Elimina un pedido existente por su identificador."""
    pedido = db.get(PedidoDB, pedido_id)
    if pedido is None:
        raise HTTPException(
            status_code=404,
            detail=f"El pedido {pedido_id} no existe",
        )

    pedido_eliminado = pedido_a_dict(pedido)
    db.delete(pedido)
    db.commit()
    return {
        "mensaje": f"Pedido {pedido_id} eliminado correctamente",
        "pedido_eliminado": pedido_eliminado,
    }


@app.put("/pedidos/{pedido_id}")
def actualizar_pedido(pedido_id: int, datos: PedidoEntrada, db: SesionDB):
    # HU2: buscamos el pedido; si no existe -> 404 Not Found
    pedido = db.get(PedidoDB, pedido_id)
    if pedido is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"El pedido {pedido_id} no existe",
        )

    # El nuevo numero no puede pertenecer a OTRO pedido -> 409 Conflict
    if existe_numero(db, datos.numero, excluir_id=pedido_id):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe otro pedido con el numero {datos.numero}",
        )

    for campo, valor in datos.model_dump().items():
        setattr(pedido, campo, valor)
    db.commit()
    db.refresh(pedido)
    return pedido_a_dict(pedido)             # 200 OK