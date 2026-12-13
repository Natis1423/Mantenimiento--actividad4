"""
verificar_migracion.py
Verifica que los pedidos quedan guardados en la base SQLite (pedidos.db)
despues de la migracion desde la lista en memoria.
"""
import sqlite3
import sys
from pathlib import Path

DB_PATH = Path(__file__).parent / "pedidos.db"
TABLA = "pedidos"


def main():
    if not DB_PATH.exists():
        print(f"[ERROR] No se encontro {DB_PATH.name}. Ejecuta primero el servidor con uvicorn.")
        sys.exit(1)

    conexion = sqlite3.connect(DB_PATH)
    try:
        cursor = conexion.cursor()
        tablas = [t[0] for t in cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        )]
        if TABLA not in tablas:
            print(f"[ERROR] La tabla '{TABLA}' no existe. Tablas encontradas: {tablas}")
            sys.exit(1)

        filas = cursor.execute(f"SELECT * FROM {TABLA}").fetchall()
        columnas = [c[0] for c in cursor.description]

        print(f"Base de datos: {DB_PATH.name}")
        print(f"Tabla: {TABLA}  |  Registros persistidos: {len(filas)}")
        print("-" * 70)
        print(" | ".join(columnas))
        print("-" * 70)
        for fila in filas:
            print(" | ".join(str(valor) for valor in fila))
        print("-" * 70)
        print("[OK] Migracion verificada: los pedidos se leen directamente desde SQLite.")
    finally:
        conexion.close()


if __name__ == "__main__":
    main()