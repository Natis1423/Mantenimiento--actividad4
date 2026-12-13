"""Configuracion de SQLAlchemy y modelo ORM para SQLite."""

import os

from dotenv import load_dotenv
from sqlalchemy import String, create_engine, func, select
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    sessionmaker,
)

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./pedidos.db")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False},
)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    """Clase base de los modelos ORM."""


class PedidoDB(Base):
    """Tabla de pedidos."""

    __tablename__ = "pedidos"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    numero: Mapped[str] = mapped_column(
        String(50), unique=True, nullable=False
    )
    cliente: Mapped[str] = mapped_column(String(255), nullable=False)
    evento: Mapped[str] = mapped_column(String(255), nullable=False)


PEDIDOS_INICIALES = [
    {
        "numero": "PED-0001",
        "cliente": "Hotel Central",
        "evento": "Cena de fin de año",
    },
    {
        "numero": "PED-0002",
        "cliente": "Club Social",
        "evento": "Matrimonio",
    },
    {
        "numero": "PED-0003",
        "cliente": "Hotel Central",
        "evento": "Congreso",
    },
]


def get_db():
    """Entrega una sesion por peticion y la cierra al terminar."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Crea la tabla y carga los pedidos iniciales si esta vacia."""
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        total = db.scalar(select(func.count()).select_from(PedidoDB))
        if total == 0:
            db.add_all(PedidoDB(**datos) for datos in PEDIDOS_INICIALES)
            db.commit()