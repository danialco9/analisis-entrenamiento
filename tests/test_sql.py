import pytest

from gym_analisis.base_datos import consulta, consultas_disponibles, tabla


def test_todas_las_consultas_se_ejecutan(con):
    for nombre in consultas_disponibles():
        consulta(con, nombre)


def test_consulta_que_no_existe(con):
    with pytest.raises(KeyError):
        consulta(con, "no_existe")


def test_resumen(con):
    fila = consulta(con, "resumen").iloc[0]
    assert fila["sesiones"] == 6
    # 10 series en total, menos 1 calentamiento, 1 a 0 kg y 1 duplicada.
    assert fila["series"] == 9


def test_epley(con):
    mejores = tabla(con, "v_mejor_serie")
    banca = mejores.query("ejercicio == 'Press banca con barra' and sesion_id == 2").iloc[0]
    assert banca["e1rm_kg"] == pytest.approx(40 * (1 + 12 / 30))
    assert banca["series"] == 1


def test_records(con):
    records = tabla(con, "v_records").query("ejercicio == 'Press banca con barra'")
    assert records["fecha"].astype(str).tolist() == ["2026-01-07", "2026-01-14"]


def test_estancamiento(con):
    banca = consulta(con, "estancamientos").set_index("ejercicio").loc["Press banca con barra"]
    assert banca["sesiones"] == 5
    assert banca["sesiones_sin_mejorar"] == 2


def test_series_por_grupo_incluye_semanas_a_cero(con):
    semanal = tabla(con, "v_series_semana_grupo")
    pierna = semanal[semanal["grupo"] == "Cuádriceps"].sort_values("semana")
    assert len(pierna) == 4
    assert pierna["series"].tolist() == [1, 0, 0, 0]


def test_secundarios_cuentan_medio(con):
    semanal = tabla(con, "v_series_semana_grupo").set_index(["semana", "grupo"])
    primera = semanal.index.get_level_values("semana").min()
    # Semana 1: 3 series de banca (tríceps secundario) + 1 de fondos (tríceps principal).
    assert semanal.loc[(primera, "Tríceps"), "series"] == pytest.approx(1 + 3 * 0.5)


def test_sesiones_por_semana(con):
    assert consulta(con, "sesiones_por_semana")["sesiones"].tolist() == [3, 1, 1, 1]
