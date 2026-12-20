import os                                         # NUEVO: para leer DB_NAME en /probar-bd

from fastapi import FastAPI, HTTPException
from sqlalchemy import text                       # NUEVO: para escribir SQL a mano

from database import engine                       # NUEVO: la conexión que está en database.py

app = FastAPI(title="My FastAPI Application", description="This is a sample FastAPI application.", version="1.0.0")

# ANTES (paso 2): datos de práctica en una lista. Ahora los pedidos vienen de MySQL.
# PEDIDOS = [
#     {"id": 1, "numero": "PED-0001", "cliente": "Hotel Central", "evento": "Cena de fin de año"},
#     {"id": 2, "numero": "PED-0002", "cliente": "Club Social", "evento": "Matrimonio"},
#     {"id": 3, "numero": "PED-0003", "cliente": "Hotel Central", "evento": "Congreso"},
# ]


# PASO 4 - NUEVO ------------------------------------------------------
# Las columnas que vamos a pedir a MySQL. Las guardamos en una variable para no repetirlas.
#
# Detalle con la HORA: con SQL escrito a mano, MySQL entrega la columna TIME como una
# duración (66600 segundos) y no como "18:30:00". Por eso le pedimos a MySQL que la
# convierta a texto con TIME_FORMAT. (En el paso 6, con el ORM, no hará falta.)
COLUMNAS = """
    id, numero, cliente, fecha,
    TIME_FORMAT(hora, '%H:%i:%s') AS hora,
    evento, estado, creado
"""


@app.get("/")
def ruta_de_prueba():
    # Devolvemos un diccionario de Python y FastAPI lo convierte en JSON
    return {"mensaje": "¡Hola! La API está funcionando"}


# NUEVO: la ruta que estaba en database.py
@app.get("/probar-bd")
def probar_base_de_datos():
    # "with engine.connect() as conexion:" abre una conexión y la CIERRA sola
    # cuando termina el bloque (aunque haya un error).
    with engine.connect() as conexion:
        # text("...") = SQL escrito a mano.  .scalar() = "dame un solo valor"
        version = conexion.execute(text("SELECT VERSION()")).scalar()
        # .scalars().all() = "dame todos los valores de la primera columna"
        tablas = conexion.execute(text("SHOW TABLES")).scalars().all()

    return {
        "conectado": True,
        "base_de_datos": os.getenv("DB_NAME"),   # leído del .env
        "version_mysql": version,
        "tablas": tablas,
    }


# ANTES (paso 2): listar desde la lista PEDIDOS
# @app.get("/pedidos")
# def listar_pedidos(numero: str | None = None):
#     if numero is None:
#         return PEDIDOS                       # sin filtro: todos
#
#     # Con filtro: nos quedamos solo con los de ese numero
#     resultado = []
#     for pedido in PEDIDOS:
#         if pedido["numero"] == numero:
#             resultado.append(pedido)
#     return resultado


# PASO 4 - NUEVO: listar desde la tabla pedidos de MySQL
@app.get("/pedidos")
def listar_pedidos(numero: str | None = None):
    with engine.connect() as conexion:
        if numero is None:
            # Sin filtro: todos, los más nuevos primero
            consulta = text(f"SELECT {COLUMNAS} FROM pedidos ORDER BY id DESC")
            filas = conexion.execute(consulta).mappings().all()
        else:
            # Con filtro: :numero es un PARÁMETRO; su valor va aparte, en el diccionario.
            # Así nadie puede "inyectar" SQL escribiendo texto raro en el filtro.
            consulta = text(f"SELECT {COLUMNAS} FROM pedidos WHERE numero = :numero")
            filas = conexion.execute(consulta, {"numero": numero}).mappings().all()

    # .mappings() permite leer cada fila como diccionario; dict() la vuelve un diccionario normal
    return [dict(fila) for fila in filas]


# ANTES (paso 2): buscar en la lista PEDIDOS
# @app.get("/pedidos/{pedido_id}")
# def obtener_pedido(pedido_id: int):
#     for pedido in PEDIDOS:
#         if pedido["id"] == pedido_id:
#             return pedido                    # lo encontramos: 200 OK
#
#     # Si el for terminó y no lo encontró -> respondemos 404 (No encontrado)
#     # "raise" lanza el error y la función termina aquí.
#     raise HTTPException(status_code=404, detail=f"El pedido {pedido_id} no existe")


# PASO 4 - NUEVO: buscar el pedido en MySQL por su id
@app.get("/pedidos/{pedido_id}")
def obtener_pedido(pedido_id: int):
    with engine.connect() as conexion:
        fila = conexion.execute(
            text(f"SELECT {COLUMNAS} FROM pedidos WHERE id = :id"),
            {"id": pedido_id},
        ).mappings().first()          # .first() = la primera fila, o None si no hay

    if fila is None:
        # Si no lo encontró -> respondemos 404 (No encontrado)
        # "raise" lanza el error y la función termina aquí.
        raise HTTPException(status_code=404, detail=f"El pedido {pedido_id} no existe")

    return dict(fila)                 # lo encontramos: 200 OK