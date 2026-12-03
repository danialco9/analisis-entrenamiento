"""Lectura y limpieza de los CSV que exporta Gym Tracker.

Los CSV vienen preparados para un Excel en español: separador ``;``, coma decimal y BOM al principio.
La limpieza no borra datos dudosos: los marca y los apunta en ``incidencias`` para poder explicarlos.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

RAIZ = Path(__file__).resolve().parent.parent
CATALOGO_POR_DEFECTO = RAIZ / "data" / "ejercicios.csv"

COLUMNAS_ENTRENOS = ["fecha", "hora", "rutina", "ejercicio", "serie", "calentamiento", "kg", "reps", "rir", "notas"]
COLUMNAS_MEDIDAS = ["fecha", "peso_kg", "grasa_pct", "cintura_cm", "pecho_cm", "brazo_cm", "muslo_cm", "notas"]

SIN_RUTINA = "Sin rutina"
GRUPO_DESCONOCIDO = "Otro"


@dataclass
class Datos:
    """Todo lo que sale de la limpieza, listo para cargar en la base de datos."""

    series: pd.DataFrame
    sesiones: pd.DataFrame
    medidas: pd.DataFrame
    ejercicios: pd.DataFrame
    secundarios: pd.DataFrame
    incidencias: pd.DataFrame = field(default_factory=pd.DataFrame)


def _leer_csv_es(origen) -> pd.DataFrame:
    return pd.read_csv(origen, sep=";", decimal=",", encoding="utf-8-sig", dtype={"hora": "string"})


def leer_entrenos(origen) -> pd.DataFrame:
    """Lee ``entrenos-AAAA-MM-DD.csv`` (una ruta o un archivo subido)."""
    df = _leer_csv_es(origen)
    faltan = set(COLUMNAS_ENTRENOS) - set(df.columns)
    if faltan:
        raise ValueError(f"Al CSV de entrenos le faltan columnas: {', '.join(sorted(faltan))}")
    return df[COLUMNAS_ENTRENOS]


def leer_medidas(origen) -> pd.DataFrame:
    """Lee ``medidas-AAAA-MM-DD.csv``. Sin archivo devuelve una tabla vacía."""
    if origen is None:
        return pd.DataFrame(columns=COLUMNAS_MEDIDAS)
    df = _leer_csv_es(origen)
    faltan = set(COLUMNAS_MEDIDAS) - set(df.columns)
    if faltan:
        raise ValueError(f"Al CSV de medidas le faltan columnas: {', '.join(sorted(faltan))}")
    return df[COLUMNAS_MEDIDAS]


def leer_catalogo(ruta: Path = CATALOGO_POR_DEFECTO) -> pd.DataFrame:
    return pd.read_csv(ruta, keep_default_na=False)


def normalizar_texto(valor) -> str | None:
    """Quita espacios sobrantes: ``"Pecho , tríceps"`` pasa a ``"Pecho, tríceps"``."""
    if pd.isna(valor):
        return None
    texto = re.sub(r"\s+", " ", str(valor)).strip()
    texto = re.sub(r"\s+,", ",", texto)
    return texto or None


def _incidencia(tipo: str, fecha, ejercicio, detalle: str) -> dict:
    return {"tipo": tipo, "fecha": fecha, "ejercicio": ejercicio, "detalle": detalle}


def _inferir_rutinas(series: pd.DataFrame) -> pd.DataFrame:
    """Pone rutina a las sesiones que no la tienen, según los ejercicios que se hicieron.

    Se queda con la rutina cuyos ejercicios más se parecen (índice de Jaccard). Si ninguna comparte
    ejercicios, la sesión queda como "Sin rutina".
    """
    con_rutina = series.dropna(subset=["rutina"])
    ejercicios_por_rutina = con_rutina.groupby("rutina")["ejercicio"].agg(set).to_dict()
    ejercicios_por_sesion = series.groupby("sesion_id")["ejercicio"].agg(set)
    rutina_por_sesion = series.groupby("sesion_id")["rutina"].first()

    inferidas = {}
    for sesion_id, rutina in rutina_por_sesion.items():
        if pd.notna(rutina):
            continue
        hechos = ejercicios_por_sesion[sesion_id]
        mejor, mejor_parecido = SIN_RUTINA, 0.0
        for nombre, ejercicios in ejercicios_por_rutina.items():
            parecido = len(hechos & ejercicios) / len(hechos | ejercicios)
            if parecido > mejor_parecido:
                mejor, mejor_parecido = nombre, parecido
        inferidas[sesion_id] = mejor

    series = series.copy()
    series["rutina_inferida"] = series["sesion_id"].isin(inferidas)
    series["rutina"] = series["rutina"].fillna(series["sesion_id"].map(inferidas))
    return series


def _peso_corporal(series: pd.DataFrame, medidas: pd.DataFrame) -> pd.Series:
    """Peso corporal de cada serie: el último pesaje anterior, o el primero si aún no había ninguno."""
    pesajes = medidas.dropna(subset=["peso_kg"]).sort_values("fecha")[["fecha", "peso_kg"]]
    if pesajes.empty:
        return pd.Series(float("nan"), index=series.index)
    orden = series[["fecha"]].reset_index().sort_values("fecha")
    unidas = pd.merge_asof(orden, pesajes, on="fecha", direction="backward")
    unidas["peso_kg"] = unidas["peso_kg"].fillna(pesajes["peso_kg"].iloc[0])
    return unidas.set_index("index")["peso_kg"].reindex(series.index)


def limpiar(entrenos: pd.DataFrame, medidas: pd.DataFrame, catalogo: pd.DataFrame | None = None) -> Datos:
    """Convierte las exportaciones en tablas limpias y apunta cada arreglo en ``incidencias``."""
    if catalogo is None:
        catalogo = leer_catalogo()
    incidencias: list[dict] = []

    # --- Medidas -----------------------------------------------------------------------------
    medidas = medidas.copy()
    medidas["fecha"] = pd.to_datetime(medidas["fecha"])
    for columna in COLUMNAS_MEDIDAS[1:-1]:
        medidas[columna] = pd.to_numeric(medidas[columna], errors="coerce")
    medidas["notas"] = medidas["notas"].map(normalizar_texto)
    medidas = medidas.drop_duplicates(subset=["fecha"], keep="last").sort_values("fecha").reset_index(drop=True)

    # --- Series ------------------------------------------------------------------------------
    df = entrenos.copy()
    df["fecha"] = pd.to_datetime(df["fecha"])
    df["hora"] = df["hora"].astype("string").str.strip()
    df["rutina"] = df["rutina"].map(normalizar_texto)
    df["ejercicio"] = df["ejercicio"].map(normalizar_texto)
    df["notas"] = df["notas"].map(normalizar_texto)
    df["calentamiento"] = df["calentamiento"].astype("string").str.strip().str.lower().isin(["sí", "si", "true"])
    for columna in ["kg", "rir"]:
        df[columna] = pd.to_numeric(df[columna], errors="coerce")
    df["reps"] = pd.to_numeric(df["reps"], errors="coerce").astype("Int64")
    df["serie"] = pd.to_numeric(df["serie"], errors="coerce").astype("Int64")

    duplicadas = df.duplicated(subset=["fecha", "hora", "ejercicio", "serie"], keep="first")
    for _, fila in df[duplicadas].iterrows():
        incidencias.append(
            _incidencia("Serie duplicada", fila.fecha, fila.ejercicio, f"serie {fila.serie} repetida; se quita")
        )
    df = df[~duplicadas]

    # Una sesión = una fecha y hora de inicio.
    inicios = df[["fecha", "hora"]].drop_duplicates().sort_values(["fecha", "hora"]).reset_index(drop=True)
    inicios["sesion_id"] = inicios.index + 1
    df = df.merge(inicios, on=["fecha", "hora"], how="left")

    sin_rutina = df.loc[df["rutina"].isna(), ["sesion_id", "fecha"]].drop_duplicates()
    df = _inferir_rutinas(df)
    for _, fila in sin_rutina.iterrows():
        rutina = df.loc[df["sesion_id"] == fila.sesion_id, "rutina"].iloc[0]
        incidencias.append(
            _incidencia("Sesión sin rutina", fila.fecha, None, f"se le asigna «{rutina}» por sus ejercicios")
        )

    # Datos del ejercicio desde el catálogo.
    catalogo = catalogo.copy()
    catalogo["peso_corporal"] = catalogo["peso_corporal"].eq("sí")
    df = df.merge(catalogo[["ejercicio", "grupo", "tipo", "peso_corporal"]], on="ejercicio", how="left")
    for nombre in sorted(df.loc[df["grupo"].isna(), "ejercicio"].unique()):
        incidencias.append(_incidencia("Ejercicio fuera del catálogo", None, nombre, "se cuenta en el grupo «Otro»"))
    df["grupo"] = df["grupo"].fillna(GRUPO_DESCONOCIDO)
    df["tipo"] = df["tipo"].fillna("Aislamiento")
    df["peso_corporal"] = df["peso_corporal"].fillna(False).astype(bool)

    # Carga real: en ejercicios con el propio cuerpo se suma el peso corporal al lastre.
    df["peso_corporal_kg"] = _peso_corporal(df, medidas).where(df["peso_corporal"])
    df["carga_kg"] = df["kg"] + df["peso_corporal_kg"].fillna(0)

    # 0 kg en una máquina o una polea no es posible: es un registro sin rellenar.
    df["kg_sospechoso"] = (df["kg"].fillna(0) <= 0) & ~df["peso_corporal"]
    df["reps_sospechosas"] = df["reps"].isna() | (df["reps"] <= 0)
    for _, fila in df[df["kg_sospechoso"] | df["reps_sospechosas"]].iterrows():
        motivo = "0 kg en un ejercicio con carga" if fila.kg_sospechoso else "repeticiones vacías o a 0"
        incidencias.append(
            _incidencia(
                "Serie sin carga",
                fila.fecha,
                fila.ejercicio,
                f"serie {fila.serie}: {motivo}; no cuenta en las métricas",
            )
        )

    df["valida"] = ~df["calentamiento"] & ~df["kg_sospechoso"] & ~df["reps_sospechosas"]
    df = df.sort_values(["sesion_id", "ejercicio", "serie"]).reset_index(drop=True)
    df["serie_id"] = df.index + 1

    sesiones = (
        df.groupby("sesion_id")
        .agg(
            fecha=("fecha", "first"),
            hora=("hora", "first"),
            rutina=("rutina", "first"),
            rutina_inferida=("rutina_inferida", "first"),
            notas=("notas", "first"),
        )
        .reset_index()
    )

    ejercicios = catalogo[["ejercicio", "grupo", "equipo", "tipo", "peso_corporal"]]
    extra = sorted(set(df["ejercicio"]) - set(ejercicios["ejercicio"]))
    if extra:
        ejercicios = pd.concat(
            [
                ejercicios,
                pd.DataFrame(
                    {
                        "ejercicio": extra,
                        "grupo": GRUPO_DESCONOCIDO,
                        "equipo": None,
                        "tipo": "Aislamiento",
                        "peso_corporal": False,
                    }
                ),
            ],
            ignore_index=True,
        )

    secundarios = (
        catalogo.assign(secundario=catalogo["secundarios"].str.split("|"))
        .explode("secundario")
        .query("secundario != ''")[["ejercicio", "secundario"]]
        .rename(columns={"secundario": "grupo"})
        .reset_index(drop=True)
    )

    columnas = [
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
    ]
    return Datos(
        series=df[columnas],
        sesiones=sesiones,
        medidas=medidas,
        ejercicios=ejercicios.reset_index(drop=True),
        secundarios=secundarios,
        incidencias=pd.DataFrame(incidencias, columns=["tipo", "fecha", "ejercicio", "detalle"]),
    )


def cargar(entrenos, medidas=None, catalogo: Path = CATALOGO_POR_DEFECTO) -> Datos:
    """Lee y limpia en un paso. Acepta rutas o archivos abiertos."""
    return limpiar(leer_entrenos(entrenos), leer_medidas(medidas), leer_catalogo(catalogo))
