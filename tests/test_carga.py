import io

import pandas as pd
import pytest

from gym_analisis.carga import cargar, normalizar_texto


def test_lee_coma_decimal(datos):
    assert 42.5 in datos.series["kg"].tolist()


def test_quita_espacios_antes_de_la_coma():
    assert normalizar_texto("Pecho , tríceps  y hombros ") == "Pecho, tríceps y hombros"
    assert normalizar_texto(None) is None


def test_una_sesion_por_fecha_y_hora(datos):
    assert len(datos.sesiones) == 6
    assert datos.sesiones["sesion_id"].tolist() == [1, 2, 3, 4, 5, 6]


def test_inferir_rutina_por_los_ejercicios(datos):
    primera = datos.sesiones.iloc[0]
    assert primera["rutina"] == "Pecho, tríceps"
    assert bool(primera["rutina_inferida"])
    assert not datos.sesiones.iloc[1:]["rutina_inferida"].any()


def test_quita_series_duplicadas(datos):
    del_dia_14 = datos.series.merge(datos.sesiones, on="sesion_id").loc[
        lambda d: d["fecha"] == pd.Timestamp("2026-01-14")
    ]
    assert len(del_dia_14) == 1
    assert "Serie duplicada" in datos.incidencias["tipo"].tolist()


def test_cero_kg_en_maquina_es_sospechoso(datos):
    prensa = datos.series[datos.series["ejercicio"] == "Prensa de piernas"].set_index("serie")
    assert bool(prensa.loc[2, "kg_sospechoso"])
    assert not bool(prensa.loc[2, "valida"])
    assert bool(prensa.loc[1, "valida"])


def test_fondos_suman_el_peso_corporal(datos):
    fondos = datos.series[datos.series["ejercicio"] == "Fondos en paralelas para tríceps"].iloc[0]
    assert fondos["peso_corporal_kg"] == 70
    assert fondos["carga_kg"] == 70
    assert bool(fondos["valida"])


def test_peso_corporal_antes_del_primer_pesaje():
    entrenos = io.StringIO(
        "fecha;hora;rutina;ejercicio;serie;calentamiento;kg;reps;rir;notas\n"
        "2026-01-01;10:00;Pecho;Fondos en paralelas para tríceps;1;no;5;8;;\n"
    )
    medidas = io.StringIO("fecha;peso_kg;grasa_pct;cintura_cm;pecho_cm;brazo_cm;muslo_cm;notas\n2026-02-01;80;;;;;;\n")
    datos = cargar(entrenos, medidas)
    assert datos.series.iloc[0]["carga_kg"] == 85


def test_calentamiento_no_cuenta(datos):
    calentamientos = datos.series[datos.series["calentamiento"]]
    assert len(calentamientos) == 1
    assert not calentamientos["valida"].any()


def test_ejercicio_fuera_del_catalogo(datos):
    assert "Otro" in datos.ejercicios.loc[datos.ejercicios["ejercicio"] == "Ejercicio inventado", "grupo"].tolist()
    assert "Ejercicio fuera del catálogo" in datos.incidencias["tipo"].tolist()


def test_sin_medidas_funciona():
    entrenos = io.StringIO(
        "fecha;hora;rutina;ejercicio;serie;calentamiento;kg;reps;rir;notas\n"
        "2026-01-01;10:00;Pecho;Press banca con barra;1;no;40;8;;\n"
    )
    datos = cargar(entrenos, None)
    assert datos.medidas.empty
    assert len(datos.series) == 1


def test_columnas_que_faltan():
    with pytest.raises(ValueError, match="faltan columnas"):
        cargar(io.StringIO("fecha;kg\n2026-01-01;10\n"))


def test_tipos_de_fecha(datos):
    assert pd.api.types.is_datetime64_any_dtype(datos.sesiones["fecha"])
