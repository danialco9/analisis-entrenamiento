# Mis entrenos en datos

[![CI](https://github.com/danialco9/analisis-entrenamiento/actions/workflows/ci.yml/badge.svg)](https://github.com/danialco9/analisis-entrenamiento/actions/workflows/ci.yml)

Análisis de mis propios entrenamientos de gimnasio. Los datos salen de [Gym Tracker](https://github.com/danialco9/gym-tracker),
la app que hice para apuntar los entrenos, y aquí los trato como trataría los datos de cualquier empresa: los limpio,
los cargo en una base de datos, respondo preguntas con SQL y lo enseño en un dashboard.

**[Ver el dashboard](https://zgvn3rtqcusdu3ybehuuoe.streamlit.app/)**. Si la app lleva tiempo sin visitas, Streamlit
tarda unos segundos en despertarla.

<p align="center">
  <img src="docs/progresion.png" width="49%" alt="Dashboard: progresión del 1RM estimado de un ejercicio con su tendencia">
  <img src="docs/grupos.png" width="49%" alt="Dashboard: series semanales por grupo muscular y mapa de calor semana a semana">
</p>

## Qué he encontrado

Datos del 29/09/2026 al 01/12/2026: 17 entrenos y 258 series de trabajo.

- **Soy constante**: desde el 20 de octubre entreno 2 o 3 días todas las semanas, sin fallar ninguna.
- **No hay ningún día de pierna desde el 29 de octubre**, por un desgarro del tendón rotuliano que me curé con fisio
  y reposo. Los datos lo marcan como el mayor
  desequilibrio (espalda y bíceps con unas 9 series por semana, pierna a cero), pero la causa no está en ellos.
- **Remo en polea baja estancado**: 6 sesiones seguidas con 45 kg × 12.
- **En press banca progreso por repeticiones y no por peso**: siempre 50 kg, pero de 8 a 10 repeticiones.
- **Dejé de apuntar el RIR** (repeticiones en reserva) a mediados de noviembre, y sin ese dato no se puede distinguir
  entre estancarse y no apretar.

El análisis completo, con gráficos y explicaciones, está en [`notebooks/analisis.ipynb`](notebooks/analisis.ipynb).

## Cómo está hecho

```
CSV exportados de la app ──► limpieza (Pandas) ──► DuckDB (tablas + vistas SQL) ──► notebook y dashboard
```

1. **Limpieza** (`gym_analisis/carga.py`). Los CSV vienen para un Excel en español (`;` y coma decimal). Normalizo
   textos, quito duplicados, asigno rutina a las sesiones que no la tienen comparando sus ejercicios (índice de
   Jaccard), marco como sospechosas las series a 0 kg en máquinas y sumo el peso corporal en los ejercicios con
   el propio cuerpo. Nada se borra sin dejar rastro: cada arreglo queda en una tabla de incidencias.
2. **Modelo de datos** (`sql/01_tablas.sql`). Cinco tablas con claves y restricciones: ejercicios, músculos
   secundarios, sesiones, series y medidas.
3. **Vistas** (`sql/02_vistas.sql`). 1RM estimado con la fórmula de Epley, mejor serie por sesión, récords con
   funciones de ventana y series semanales por grupo muscular (rellenando con 0 las semanas sin entreno).
4. **Consultas** (`sql/consultas/`). Una por pregunta: constancia, estancamientos, reparto muscular, registro del RIR...
5. **Tendencias** (`gym_analisis/progresion.py`). Regresión lineal del 1RM estimado por ejercicio. Con tan pocas
   sesiones no tiene sentido un modelo más complejo, así que lo uso para comparar ejercicios, no para predecir.
6. **Dashboard** (`dashboard.py`). Streamlit y Plotly. Cada tabla deja ver la consulta SQL que la genera.

**Tecnologías:** Python, Pandas, NumPy, SQL, DuckDB, Streamlit, Plotly, Matplotlib, Jupyter, pytest, GitHub Actions.

## Probarlo

```bash
python -m venv .venv
.venv\Scripts\activate          # en Linux o Mac: source .venv/bin/activate
pip install -r requirements-dev.txt

streamlit run dashboard.py      # el dashboard
pytest                          # los tests
```

Si usas Gym Tracker puedes ver tus propios datos: en la app ve a **Cuenta**, descarga los CSV de entrenos y
medidas y súbelos desde la barra lateral del dashboard. Se procesan en memoria y no se guardan.

Para actualizar el análisis con datos nuevos, sustituye los archivos de `data/raw/` por una exportación más reciente
y vuelve a ejecutar el notebook.

## Estructura

```
data/
  raw/                 exportaciones de la app (entrenos.csv, medidas.csv)
  ejercicios.csv       grupo muscular, equipo y tipo de cada ejercicio
gym_analisis/          limpieza, carga en DuckDB y tendencias
sql/                   esquema, vistas y una consulta por pregunta
notebooks/             el análisis (crear_notebook.py lo genera)
dashboard.py           el dashboard de Streamlit
tests/                 27 tests con datos inventados que reproducen los fallos reales
```

## Limitaciones

- 17 sesiones en 9 semanas: suficiente para ver patrones, poco para modelos predictivos.
- El 1RM estimado pierde precisión por encima de 10-12 repeticiones. Sirve para comparar en el tiempo, no como un
  máximo real.
- Solo analizo lo que está registrado: un hueco en los datos no prueba que no entrenara.
