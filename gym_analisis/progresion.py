"""Tendencia de fuerza por ejercicio: cuánto mejora por semana y hacia dónde va.

Con pocas sesiones una recta es lo más honesto que se puede ajustar. Se da junto a su R² y al número
de sesiones para que se vea cuánto fiarse.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

MIN_SESIONES = 4


@dataclass(frozen=True)
class Tendencia:
    ejercicio: str
    sesiones: int
    kg_por_semana: float
    r2: float
    e1rm_actual_kg: float
    e1rm_previsto_kg: float
    semanas_vista: int


def epley(kg: float, reps: int) -> float:
    """1RM estimado con la fórmula de Epley."""
    return kg * (1 + reps / 30)


def tendencia(mejores: pd.DataFrame, ejercicio: str, semanas_vista: int = 4) -> Tendencia | None:
    """Ajusta una recta al 1RM estimado de cada sesión de ``ejercicio``.

    ``mejores`` es la vista ``v_mejor_serie``. Devuelve ``None`` con menos de ``MIN_SESIONES``.
    """
    datos = mejores[mejores["ejercicio"] == ejercicio].sort_values("fecha")
    if len(datos) < MIN_SESIONES:
        return None
    fechas = pd.to_datetime(datos["fecha"])
    semanas = ((fechas - fechas.iloc[0]).dt.days / 7).to_numpy(dtype=float)
    valores = datos["e1rm_kg"].to_numpy(dtype=float)
    pendiente, origen = np.polyfit(semanas, valores, 1)
    ajuste = pendiente * semanas + origen
    total = ((valores - valores.mean()) ** 2).sum()
    r2 = 1 - ((valores - ajuste) ** 2).sum() / total if total > 0 else 0.0
    actual = float(pendiente * semanas[-1] + origen)
    return Tendencia(
        ejercicio=ejercicio,
        sesiones=len(datos),
        kg_por_semana=float(pendiente),
        r2=float(r2),
        e1rm_actual_kg=actual,
        e1rm_previsto_kg=actual + float(pendiente) * semanas_vista,
        semanas_vista=semanas_vista,
    )


def tendencias(mejores: pd.DataFrame, semanas_vista: int = 4) -> pd.DataFrame:
    """Una fila por ejercicio con datos suficientes, de más a menos mejora semanal."""
    filas = [tendencia(mejores, nombre, semanas_vista) for nombre in mejores["ejercicio"].unique()]
    tabla = pd.DataFrame([vars(t) for t in filas if t is not None])
    if tabla.empty:
        return tabla
    return tabla.sort_values("kg_por_semana", ascending=False).reset_index(drop=True)


def como_progresa(mejores: pd.DataFrame, ejercicio: str) -> str:
    """Compara la primera y la última sesión: ¿ha subido el peso, las repeticiones o nada?"""
    datos = mejores[mejores["ejercicio"] == ejercicio].sort_values("fecha")
    if len(datos) < 2:
        return "Pocos datos"
    primera, ultima = datos.iloc[0], datos.iloc[-1]
    sube_peso = ultima["carga_max_kg"] > primera["carga_max_kg"]
    sube_reps = ultima["carga_max_kg"] == primera["carga_max_kg"] and ultima["reps"] > primera["reps"]
    if sube_peso:
        return "Sube el peso"
    if sube_reps:
        return "Mismo peso, más repeticiones"
    return "Sin cambios"
