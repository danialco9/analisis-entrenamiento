import pandas as pd
import pytest

from gym_analisis.progresion import como_progresa, epley, tendencia, tendencias


def _mejores(valores, carga=None, reps=None):
    n = len(valores)
    return pd.DataFrame(
        {
            "ejercicio": "Press",
            "fecha": pd.date_range("2026-01-05", periods=n, freq="7D"),
            "e1rm_kg": valores,
            "carga_max_kg": carga or [50.0] * n,
            "reps": reps or [8] * n,
        }
    )


def test_epley():
    assert epley(100, 0) == 100
    assert epley(60, 10) == pytest.approx(80)


def test_tendencia_lineal():
    t = tendencia(_mejores([60.0, 61.0, 62.0, 63.0, 64.0]), "Press", semanas_vista=4)
    assert t.kg_por_semana == pytest.approx(1.0)
    assert t.r2 == pytest.approx(1.0)
    assert t.e1rm_previsto_kg == pytest.approx(68.0)


def test_pocas_sesiones():
    assert tendencia(_mejores([60.0, 61.0, 62.0]), "Press") is None
    assert tendencias(_mejores([60.0, 61.0])).empty


def test_valores_iguales_no_dividen_por_cero():
    t = tendencia(_mejores([60.0] * 5), "Press")
    assert t.kg_por_semana == pytest.approx(0)
    assert t.r2 == 0


def test_como_progresa():
    assert como_progresa(_mejores([60, 62], carga=[50, 50], reps=[8, 10]), "Press") == "Mismo peso, más repeticiones"
    assert como_progresa(_mejores([60, 64], carga=[50, 55], reps=[8, 8]), "Press") == "Sube el peso"
    assert como_progresa(_mejores([60, 60]), "Press") == "Sin cambios"
    assert como_progresa(_mejores([60]), "Press") == "Pocos datos"
