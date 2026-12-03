"""Dashboard de mis entrenos. Ejecutar con: streamlit run dashboard.py"""

from __future__ import annotations

import io

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from gym_analisis import cargar, consulta, crear_base, tabla
from gym_analisis.base_datos import CARPETA_CONSULTAS
from gym_analisis.carga import RAIZ
from gym_analisis.progresion import como_progresa, tendencia

AZUL = "#257de0"
NARANJA = "#f47230"
GRIS = "#9c9c9c"
TINTA = "#191919"
TINTA_2 = "#666666"
REJILLA = "#e7e7e7"
EJE = "#c2c2c2"
RAMPA_AZUL = ["#ffffff", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
SERIES_REFERENCIA = 10

st.set_page_config(page_title="Mis entrenos en datos", layout="wide")


def kg(valor: float) -> str:
    """68,3 kg, con coma decimal."""
    return f"{valor:.1f} kg".replace(".", ",")


def estilo(fig: go.Figure, alto: int = 340) -> go.Figure:
    fig.update_layout(
        height=alto,
        margin=dict(l=8, r=8, t=8, b=8),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(family="system-ui, -apple-system, Segoe UI, sans-serif", color=TINTA_2, size=13),
        hoverlabel=dict(bgcolor="white", font_color=TINTA),
        showlegend=False,
        separators=",.",
    )
    fig.update_xaxes(showgrid=False, linecolor=EJE, ticks="")
    fig.update_yaxes(gridcolor=REJILLA, zeroline=False, linecolor=EJE)
    return fig


@st.cache_data(show_spinner=False)
def analizar(entrenos: bytes, medidas: bytes | None) -> dict[str, pd.DataFrame]:
    datos = cargar(io.BytesIO(entrenos), io.BytesIO(medidas) if medidas else None)
    con = crear_base(datos)
    resultado = {nombre: tabla(con, nombre) for nombre in ["v_mejor_serie", "v_records", "v_series_semana_grupo"]}
    for nombre in [
        "resumen",
        "estancamientos",
        "series_por_grupo",
        "ultimo_dia_por_grupo",
        "sesiones_por_semana",
        "constancia",
        "registro_rir",
        "dia_y_hora",
    ]:
        resultado[nombre] = consulta(con, nombre)
    resultado["incidencias"] = datos.incidencias
    resultado["medidas"] = datos.medidas
    con.close()
    return resultado


def mostrar_sql(nombre: str) -> None:
    ruta = next(CARPETA_CONSULTAS.glob(f"[0-9][0-9]_{nombre}.sql"))
    with st.expander("Ver la consulta SQL"):
        st.code(ruta.read_text(encoding="utf-8"), language="sql")


# --- Datos ---------------------------------------------------------------------------------------
with st.sidebar:
    st.header("Datos")
    st.write(
        "Por defecto se ven mis entrenos. Si usas Gym Tracker, sube tus CSV (Cuenta → Exportar) "
        "y verás los tuyos. Se procesan en memoria y no se guardan."
    )
    subido_entrenos = st.file_uploader("entrenos-....csv", type="csv")
    subido_medidas = st.file_uploader("medidas-....csv (opcional)", type="csv")

if subido_entrenos is not None:
    bytes_entrenos = subido_entrenos.getvalue()
    bytes_medidas = subido_medidas.getvalue() if subido_medidas is not None else None
    origen = "tus datos"
else:
    bytes_entrenos = (RAIZ / "data" / "raw" / "entrenos.csv").read_bytes()
    ruta_medidas = RAIZ / "data" / "raw" / "medidas.csv"
    bytes_medidas = ruta_medidas.read_bytes() if ruta_medidas.exists() else None
    origen = "mis datos"

try:
    r = analizar(bytes_entrenos, bytes_medidas)
except ValueError as error:
    st.error(f"No he podido leer el archivo: {error}")
    st.stop()

resumen = r["resumen"].iloc[0]
if pd.isna(resumen["sesiones"]) or resumen["sesiones"] == 0:
    st.warning("El archivo no tiene series de trabajo que analizar.")
    st.stop()

# --- Cabecera ------------------------------------------------------------------------------------
st.title("Mis entrenos en datos")
st.caption(
    f"Análisis de {origen} exportados de Gym Tracker, del {resumen['primera']:%d/%m/%Y} "
    f"al {resumen['ultima']:%d/%m/%Y}. Limpieza con Pandas, cálculos en SQL (DuckDB) y gráficos con Plotly."
)

c1, c2, c3, c4 = st.columns(4)
c1.metric("Entrenos", int(resumen["sesiones"]))
c2.metric("Series de trabajo", int(resumen["series"]))
c3.metric("Kilos movidos", f"{resumen['volumen_kg'] / 1000:,.1f} t".replace(".", ","))
c4.metric("Semanas con entreno", f"{int(resumen['semanas_con_entreno'])} de {int(resumen['semanas_totales'])}")

pestanas = st.tabs(["Progresión", "Grupos musculares", "Constancia", "Calidad del dato"])

# --- Progresión ----------------------------------------------------------------------------------
with pestanas[0]:
    mejores = r["v_mejor_serie"]
    estanc = r["estancamientos"]
    orden = mejores["ejercicio"].value_counts().index.tolist()
    ejercicio = st.selectbox("Ejercicio", orden)
    datos_ej = mejores[mejores["ejercicio"] == ejercicio].sort_values("fecha")
    fila = estanc.set_index("ejercicio").loc[ejercicio]
    t = tendencia(mejores, ejercicio)

    k1, k2, k3, k4 = st.columns(4)
    k1.metric("1RM estimado actual", kg(fila["e1rm_ultimo_kg"]))
    k2.metric("Mejora desde el inicio", f"{fila['mejora_pct']:+.0f} %")
    k3.metric("Sesiones sin récord", int(fila["sesiones_sin_mejorar"]))
    k4.metric("Cómo progresa", como_progresa(mejores, ejercicio))

    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=datos_ej["fecha"],
            y=datos_ej["e1rm_kg"],
            mode="lines+markers",
            line=dict(color=AZUL, width=2),
            marker=dict(size=9, color=AZUL, line=dict(color="white", width=2)),
            customdata=datos_ej[["carga_kg", "reps", "series"]],
            hovertemplate="%{x|%d/%m}<br><b>%{y:.1f} kg</b> de 1RM estimado"
            "<br>Mejor serie: %{customdata[0]} kg × %{customdata[1]}<br>%{customdata[2]} series<extra></extra>",
        )
    )
    if t is not None:
        ultima = pd.to_datetime(datos_ej["fecha"].iloc[-1])
        ultimo_valor = float(datos_ej["e1rm_kg"].iloc[-1])
        fig.add_trace(
            go.Scatter(
                x=[ultima, ultima + pd.Timedelta(weeks=t.semanas_vista)],
                y=[ultimo_valor, ultimo_valor + t.kg_por_semana * t.semanas_vista],
                mode="lines",
                line=dict(color=GRIS, width=2, dash="dot"),
                hovertemplate="Si sigue la tendencia: <b>%{y:.1f} kg</b><extra></extra>",
            )
        )
    fig.update_xaxes(tickformat="%d/%m")
    fig.update_yaxes(title_text="1RM estimado (kg)", title_font_size=12)
    st.plotly_chart(estilo(fig), use_container_width=True, config={"displayModeBar": False})
    if t is not None:
        st.caption(
            f"Línea de puntos: hacia dónde iría en {t.semanas_vista} semanas si siguiera igual "
            f"({f'{t.kg_por_semana:+.1f}'.replace('.', ',')} kg por semana, "
            f"R² = {f'{t.r2:.2f}'.replace('.', ',')}, {t.sesiones} sesiones). Es una tendencia, "
            "no una predicción: con tan pocas sesiones puede cambiar mucho."
        )
    else:
        st.caption("Hacen falta al menos 4 sesiones de este ejercicio para dibujar la tendencia.")

    st.subheader("¿Dónde me he estancado?")
    tabla_estanc = estanc.assign(
        Estado=lambda d: d["sesiones_sin_mejorar"].map(
            lambda n: "Estancado" if n >= 3 else ("Vigilar" if n == 2 else "Mejorando")
        )
    ).query("sesiones >= 3")
    st.dataframe(
        tabla_estanc[
            [
                "Estado",
                "ejercicio",
                "grupo",
                "sesiones",
                "sesiones_sin_mejorar",
                "e1rm_inicial_kg",
                "e1rm_mejor_kg",
                "mejora_pct",
                "ultima_carga_kg",
                "ultimas_reps",
            ]
        ].rename(
            columns={
                "ejercicio": "Ejercicio",
                "grupo": "Grupo",
                "sesiones": "Sesiones",
                "sesiones_sin_mejorar": "Sin récord",
                "e1rm_inicial_kg": "1RM inicial",
                "e1rm_mejor_kg": "1RM mejor",
                "mejora_pct": "Mejora %",
                "ultima_carga_kg": "Último kg",
                "ultimas_reps": "Últimas reps",
            }
        ),
        hide_index=True,
        use_container_width=True,
    )
    st.caption(
        "Estancado = 3 o más sesiones seguidas sin superar el mejor 1RM estimado. Solo ejercicios con 3+ sesiones."
    )
    mostrar_sql("estancamientos")

# --- Grupos musculares ---------------------------------------------------------------------------
with pestanas[1]:
    semanal = r["v_series_semana_grupo"]
    por_grupo = r["series_por_grupo"].sort_values("media_semanal")
    izq, der = st.columns([2, 3])
    with izq:
        st.subheader("Series por semana, de media")
        fig = go.Figure(
            go.Bar(
                x=por_grupo["media_semanal"],
                y=por_grupo["grupo"],
                orientation="h",
                marker=dict(color=AZUL, cornerradius=4),
                hovertemplate="%{y}: <b>%{x:.1f}</b> series por semana<extra></extra>",
            )
        )
        fig.add_vline(x=SERIES_REFERENCIA, line=dict(color=TINTA_2, width=1))
        fig.add_annotation(
            x=SERIES_REFERENCIA,
            y=1,
            yref="paper",
            text="10 series",
            showarrow=False,
            xanchor="left",
            yanchor="top",
            xshift=4,
            font=dict(size=11, color=TINTA_2),
        )
        fig.update_xaxes(gridcolor=REJILLA, showgrid=True)
        fig.update_yaxes(showgrid=False)
        st.plotly_chart(estilo(fig, 420), use_container_width=True, config={"displayModeBar": False})
        st.caption(
            "El músculo principal de cada ejercicio cuenta 1 serie y los secundarios media. "
            "La línea marca 10 series semanales, una referencia habitual para ganar músculo."
        )
    with der:
        st.subheader("Semana a semana")
        malla = semanal.pivot(index="grupo", columns="semana", values="series").reindex(por_grupo["grupo"])
        fig = go.Figure(
            go.Heatmap(
                z=malla.values,
                x=[pd.to_datetime(c).strftime("%d/%m") for c in malla.columns],
                y=malla.index,
                colorscale=[[i / (len(RAMPA_AZUL) - 1), c] for i, c in enumerate(RAMPA_AZUL)],
                xgap=2,
                ygap=2,
                colorbar=dict(title=dict(text="series", side="right"), thickness=10, outlinewidth=0),
                hovertemplate="%{y}, semana del %{x}: <b>%{z}</b> series<extra></extra>",
            )
        )
        fig.update_xaxes(title_text="Semana que empieza el...", title_font_size=12, linecolor="white")
        fig.update_yaxes(showgrid=False, linecolor="white")
        st.plotly_chart(estilo(fig, 420), use_container_width=True, config={"displayModeBar": False})

    st.subheader("Último día de cada grupo")
    st.dataframe(
        r["ultimo_dia_por_grupo"]
        .assign(ultimo_dia=lambda d: pd.to_datetime(d["ultimo_dia"]).dt.strftime("%d/%m/%Y"))
        .rename(
            columns={
                "grupo": "Grupo",
                "ultimo_dia": "Último día",
                "dias_sin_entrenar": "Días desde entonces",
                "sesiones": "Sesiones",
            }
        ),
        hide_index=True,
        use_container_width=True,
    )
    mostrar_sql("ultimo_dia_por_grupo")

# --- Constancia ----------------------------------------------------------------------------------
with pestanas[2]:
    izq, der = st.columns(2)
    with izq:
        st.subheader("Entrenos por semana")
        sps = r["sesiones_por_semana"]
        fig = go.Figure(
            go.Bar(
                x=sps["semana"],
                y=sps["sesiones"],
                marker=dict(color=AZUL, cornerradius=4),
                hovertemplate="Semana del %{x|%d/%m}: <b>%{y}</b> entrenos<extra></extra>",
            )
        )
        fig.update_xaxes(tickformat="%d/%m")
        fig.update_yaxes(dtick=1)
        st.plotly_chart(estilo(fig), use_container_width=True, config={"displayModeBar": False})
        st.caption("Las semanas a 0 son semanas sin ningún entreno registrado.")
    with der:
        st.subheader("Qué días entreno")
        dyh = r["dia_y_hora"]
        dias = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
        dyh = dyh.set_index("dia").reindex(dias, fill_value=0).reset_index()
        fig = go.Figure()
        fig.add_trace(
            go.Bar(
                x=dyh["dia"],
                y=dyh["por_la_manana"],
                name="Mañana",
                marker=dict(color=AZUL),
                hovertemplate="%{x} por la mañana: <b>%{y}</b><extra></extra>",
            )
        )
        fig.add_trace(
            go.Bar(
                x=dyh["dia"],
                y=dyh["por_la_tarde"],
                name="Tarde",
                marker=dict(color=NARANJA, cornerradius=4),
                hovertemplate="%{x} por la tarde: <b>%{y}</b><extra></extra>",
            )
        )
        estilo(fig)
        fig.update_layout(
            barmode="stack",
            showlegend=True,
            legend=dict(orientation="h", y=1.08, x=0, font=dict(color=TINTA_2), traceorder="normal"),
            bargap=0.35,
        )
        fig.update_traces(marker_line=dict(color="white", width=2))
        fig.update_yaxes(dtick=1)
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        st.caption("Mañana = antes de las 14:00.")

    st.subheader("Días entre un entreno y el siguiente")
    cons = r["constancia"]
    hueco = cons["dias_desde_anterior"].max()
    media = cons["dias_desde_anterior"].median()
    m1, m2 = st.columns(2)
    m1.metric("Lo normal (mediana)", f"{media:.0f} días")
    m2.metric("El parón más largo", f"{hueco:.0f} días")
    mostrar_sql("constancia")

# --- Calidad del dato ----------------------------------------------------------------------------
with pestanas[3]:
    st.write("Antes de analizar nada reviso los datos. Nada se borra a escondidas: cada arreglo queda apuntado aquí.")
    incid = r["incidencias"]
    if incid.empty:
        st.success("No he encontrado ningún problema en los datos.")
    else:
        conteo = incid["tipo"].value_counts()
        cols = st.columns(len(conteo))
        for col, (tipo, n) in zip(cols, conteo.items(), strict=True):
            col.metric(tipo, n)
        st.dataframe(
            incid.assign(
                fecha=lambda d: pd.to_datetime(d["fecha"]).dt.strftime("%d/%m/%Y").fillna(""),
                ejercicio=lambda d: d["ejercicio"].fillna(""),
            ).rename(columns=str.capitalize),
            hide_index=True,
            use_container_width=True,
        )

    st.subheader("¿Apunto el RIR?")
    rir = r["registro_rir"]
    fig = go.Figure(
        go.Bar(
            x=rir["semana"],
            y=rir["pct_con_rir"],
            text=["0 %" if v == 0 else "" for v in rir["pct_con_rir"]],
            textposition="outside",
            textfont=dict(color=TINTA_2),
            marker=dict(color=AZUL, cornerradius=4),
            hovertemplate="Semana del %{x|%d/%m}: <b>%{y:.0f} %</b> de series con RIR<extra></extra>",
        )
    )
    fig.update_xaxes(tickformat="%d/%m")
    fig.update_yaxes(range=[0, 100], ticksuffix=" %")
    st.plotly_chart(estilo(fig, 280), use_container_width=True, config={"displayModeBar": False})
    st.caption(
        "El RIR son las repeticiones que te quedan en reserva. Sin él no se puede saber si una serie "
        "fue al límite o sobraban fuerzas, y eso cambia cuándo conviene subir el peso. "
        "Las semanas sin barra ni etiqueta son semanas sin entrenos."
    )
    mostrar_sql("registro_rir")
