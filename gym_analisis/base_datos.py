"""Carga los datos limpios en DuckDB y ejecuta las consultas de ``sql/``."""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd

from gym_analisis.carga import RAIZ, Datos

CARPETA_SQL = RAIZ / "sql"
CARPETA_CONSULTAS = CARPETA_SQL / "consultas"

# Tabla de destino -> (atributo de Datos, columnas en el orden de la tabla)
TABLAS = {
    "ejercicios": ("ejercicios", ["ejercicio", "grupo", "equipo", "tipo", "peso_corporal"]),
    "ejercicio_secundarios": ("secundarios", ["ejercicio", "grupo"]),
    "sesiones": ("sesiones", ["sesion_id", "fecha", "hora", "rutina", "rutina_inferida", "notas"]),
    "series": (
        "series",
        [
            "serie_id",
            "sesion_id",
            "ejercicio",
            "serie",
            "calentamiento",
            "kg",
            "reps",
            "rir",
            "peso_corporal_kg",
            "carga_kg",
            "kg_sospechoso",
            "reps_sospechosas",
            "valida",
        ],
    ),
    "medidas": (
        "medidas",
        ["fecha", "peso_kg", "grasa_pct", "cintura_cm", "pecho_cm", "brazo_cm", "muslo_cm", "notas"],
    ),
}


def crear_base(datos: Datos, ruta: str | Path = ":memory:") -> duckdb.DuckDBPyConnection:
    """Crea las tablas y vistas y las llena con ``datos``. Por defecto, en memoria."""
    con = duckdb.connect(str(ruta))
    con.execute((CARPETA_SQL / "01_tablas.sql").read_text(encoding="utf-8"))
    for tabla, (atributo, columnas) in TABLAS.items():
        df = getattr(datos, atributo)[columnas]
        con.register("_origen", df)
        con.execute(f"INSERT INTO {tabla} SELECT {', '.join(columnas)} FROM _origen")
        con.unregister("_origen")
    con.execute((CARPETA_SQL / "02_vistas.sql").read_text(encoding="utf-8"))
    return con


def consultas_disponibles() -> list[str]:
    """Nombres de las consultas, sin número ni extensión: ``resumen``, ``constancia``..."""
    return [ruta.stem.split("_", 1)[1] for ruta in sorted(CARPETA_CONSULTAS.glob("*.sql"))]


def consulta(con: duckdb.DuckDBPyConnection, nombre: str) -> pd.DataFrame:
    """Ejecuta ``sql/consultas/NN_<nombre>.sql`` y devuelve el resultado."""
    rutas = list(CARPETA_CONSULTAS.glob(f"[0-9][0-9]_{nombre}.sql"))
    if not rutas:
        raise KeyError(f"No hay ninguna consulta llamada «{nombre}». Hay: {', '.join(consultas_disponibles())}")
    return con.execute(rutas[0].read_text(encoding="utf-8")).df()


def tabla(con: duckdb.DuckDBPyConnection, nombre: str) -> pd.DataFrame:
    """Una tabla o vista entera, por ejemplo ``v_mejor_serie``."""
    return con.execute(f"SELECT * FROM {nombre}").df()
