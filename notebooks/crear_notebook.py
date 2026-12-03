"""Genera notebooks/analisis.ipynb. Ejecutar desde la raíz: python notebooks/crear_notebook.py

El notebook se escribe desde aquí para poder revisar los cambios en git como texto normal.
Después se ejecuta con: jupyter nbconvert --to notebook --execute --inplace notebooks/analisis.ipynb
"""

from pathlib import Path

import nbformat as nbf

celdas: list = []


def md(texto: str) -> None:
    celdas.append(nbf.v4.new_markdown_cell(texto.strip()))


def py(codigo: str) -> None:
    celdas.append(nbf.v4.new_code_cell(codigo.strip()))


md("""
# Mis entrenos en datos

Llevo registrando mis entrenos en [Gym Tracker](https://github.com/danialco9/gym-tracker), la app que hice,
desde finales de septiembre de 2026. Aquí analizo lo que hay en esos registros con las mismas herramientas que
usaría con los datos de una empresa: limpieza con Pandas, consultas SQL sobre DuckDB y gráficos con Matplotlib.

Las preguntas que quiero responder:

1. ¿Soy constante?
2. ¿En qué ejercicios estoy mejorando y en cuáles me he estancado?
3. ¿Reparto bien el trabajo entre grupos musculares?
4. ¿Qué tal registro los datos?

Los datos van del 29/09/2026 al 01/12/2026. Las conclusiones escritas se refieren a ese periodo; el código
vale para cualquier exportación nueva.
""")

py("""
import sys
from pathlib import Path

RAIZ = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
sys.path.insert(0, str(RAIZ))

import matplotlib.pyplot as plt
import pandas as pd

from gym_analisis import cargar, consulta, crear_base, tabla
from gym_analisis.progresion import como_progresa, tendencias

pd.set_option("display.max_columns", 20)
pd.set_option("display.width", 140)

AZUL, NARANJA, GRIS = "#257de0", "#f47230", "#9c9c9c"
plt.rcParams.update({
    "figure.dpi": 110, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#c2c2c2", "axes.grid": True, "axes.grid.axis": "y", "grid.color": "#e7e7e7",
    "axes.labelcolor": "#666666", "xtick.color": "#666666", "ytick.color": "#666666",
    "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
})

datos = cargar(RAIZ / "data/raw/entrenos.csv", RAIZ / "data/raw/medidas.csv")
con = crear_base(datos)
""")

md("""
## 1. Qué hay en los datos y cómo los he limpiado

La app exporta dos CSV pensados para un Excel en español (separador `;` y coma decimal): uno con cada serie que
hago y otro con mis pesajes. La limpieza está en `gym_analisis/carga.py`. No borro nada a escondidas: lo que
arreglo o descarto queda apuntado en una tabla de incidencias.
""")

py("""
print(f"{len(datos.series)} series en {len(datos.sesiones)} sesiones y {len(datos.medidas)} pesajes")
datos.incidencias
""")

md("""
Hay dos tipos de problema:

- **Dos sesiones sin rutina.** Son las dos primeras. Les asigno la rutina cuyos ejercicios más se parecen
  (índice de Jaccard) y lo dejo marcado con `rutina_inferida`.
- **Cinco series a 0 kg en máquinas de pierna.** En una máquina no se puede mover 0 kg, así que lo más probable es
  que las apuntara sin poner el peso. No cuentan para las métricas de fuerza.

En los fondos sí es normal ver 0 kg, porque se hacen con el propio cuerpo. Ahí sumo mi peso corporal del último
pesaje para que la carga sea real.

Con los datos limpios los cargo en DuckDB. El esquema está en `sql/01_tablas.sql` y las vistas que uso para casi
todo en `sql/02_vistas.sql`. La más importante, `v_mejor_serie`, guarda la mejor serie de cada ejercicio en cada
sesión según el **1RM estimado** (fórmula de Epley: `kg × (1 + reps / 30)`). Así puedo comparar una serie de
50 kg × 8 con otra de 45 kg × 12.
""")

py("""
consulta(con, "resumen")
""")

md("""
## 2. ¿Soy constante?
""")

py("""
sps = consulta(con, "sesiones_por_semana")
fig, ax = plt.subplots(figsize=(9, 3))
ax.bar(sps["semana"], sps["sesiones"], width=5, color=AZUL)
ax.set_title("Entrenos por semana")
ax.set_yticks(range(0, int(sps["sesiones"].max()) + 1))
ax.xaxis.set_major_formatter(plt.matplotlib.dates.DateFormatter("%d/%m"))
plt.show()

consulta(con, "constancia")["dias_desde_anterior"].describe()[["50%", "max"]]
""")

md("""
Desde el 20 de octubre entreno **2 o 3 días por semana sin fallar ninguna semana**, y lo normal es que pasen 2 días
entre un entreno y el siguiente. El único hueco grande son los 21 días entre el 29 de septiembre y el 20 de octubre.
Ojo, es un hueco en el registro, no necesariamente en el gimnasio.
""")

py("""
consulta(con, "dia_y_hora")
""")

md("""
El martes es mi día fijo (6 de 17 entrenos). Entre mañana y tarde voy casi a partes iguales (8 y 9) y no hay
ningún entreno en fin de semana.

## 3. ¿Dónde mejoro y dónde me he estancado?
""")

py("""
mejores = tabla(con, "v_mejor_serie")
principales = mejores["ejercicio"].value_counts().head(6).index

# Mismo eje para todos: % de mejora sobre la primera sesión. Con un eje por gráfico,
# subir 0,6 kg parecería lo mismo que subir 14.
fig, ejes = plt.subplots(2, 3, figsize=(11, 5.5), sharex=True, sharey=True)
for ax, nombre in zip(ejes.flat, principales):
    d = mejores[mejores["ejercicio"] == nombre].sort_values("fecha")
    mejora = 100 * (d["e1rm_kg"] / d["e1rm_kg"].iloc[0] - 1)
    ax.axhline(0, color="#c2c2c2", lw=1)
    ax.plot(d["fecha"], mejora, color=AZUL, lw=2, marker="o", ms=5, mec="white")
    ax.annotate(f"{mejora.iloc[-1]:+.0f} %".replace(".", ","), (d["fecha"].iloc[-1], mejora.iloc[-1]),
                xytext=(0, 7), textcoords="offset points", ha="center", fontsize=9, color="#191919")
    ax.set_title(nombre, fontsize=10)
    ax.xaxis.set_major_formatter(plt.matplotlib.dates.DateFormatter("%d/%m"))
    ax.tick_params(axis="x", labelrotation=45, labelsize=8)
ejes.flat[0].set_ylim(top=ejes.flat[0].get_ylim()[1] + 4)
fig.supylabel("1RM estimado: % sobre la primera sesión", color="#666666", fontsize=10)
fig.tight_layout()
plt.show()
""")

py("""
estanc = consulta(con, "estancamientos").query("sesiones >= 3")
estanc["como_progresa"] = estanc["ejercicio"].map(lambda e: como_progresa(mejores, e))
estanc
""")

md("""
Lo que veo:

- **Remo en polea baja: estancado.** Llevo 6 sesiones seguidas con 45 kg × 12. Como saco las 12 repeticiones
  todas las veces, lo más probable es que pueda con más y simplemente no haya subido el peso.
- **Press banca: mejoro con repeticiones, no con peso.** Siempre 50 kg, pero he pasado de 7-8 repeticiones a 10.
  Es progresión (el 1RM estimado sube un 5 %), aunque más lenta que en el resto.
- **Jalón (+22 %) y remo en T (+19 %)** son los que mejor van de los seis que más repito: siguen marcando récord
  en la última sesión. El remo en polea baja sube más en total (+29 %), pero todo en las tres primeras sesiones. Fuera de esos seis, la contractora sube un 35 % y el press en máquina un 14 %.
  Las extensiones de tríceps y las elevaciones laterales salen con mejoras enormes, pero es porque empecé con
  muy poco peso, no hay que leerlas igual.
- **Curl en polea**: 3 sesiones sin récord, pero porque subí de 27 a 29,5 kg y bajé repeticiones. Es normal
  después de subir el peso. Hay que vigilarlo, no es un estancamiento todavía.

El tríceps "katana" también sale estancado, pero no es comparable: empecé con 10 kg × 8, bajé a 5 kg × 12 y
desde entonces cambio de peso dentro de la misma sesión (de 7,5 a 10 kg). Con tan pocas sesiones no lo tomaría
en serio.
""")

md("""
### Tendencia

Para cada ejercicio con 4 o más sesiones ajusto una recta al 1RM estimado. La pendiente dice cuántos kilos gano
por semana y el R² cuánto se parece mi progreso a una línea recta. Con 5-8 puntos esto es una descripción, no un
modelo para predecir: lo uso para comparar ejercicios entre sí.
""")

py("""
tendencias(mejores)[["ejercicio", "sesiones", "kg_por_semana", "r2", "e1rm_actual_kg", "e1rm_previsto_kg"]].round(2)
""")

md("""
## 4. ¿Reparto bien el trabajo entre músculos?

Cuento las series de cada semana por grupo muscular: 1 para el músculo principal del ejercicio y 0,5 para cada
secundario (por ejemplo, el press banca cuenta 1 para pecho y 0,5 para tríceps y hombro).
""")

py("""
semanal = tabla(con, "v_series_semana_grupo")
malla = semanal.pivot(index="grupo", columns="semana", values="series")
malla = malla.loc[malla.mean(axis=1).sort_values(ascending=False).index]

fig, ax = plt.subplots(figsize=(10, 4.5))
im = ax.imshow(malla.values, cmap="Blues", aspect="auto")
ax.set_yticks(range(len(malla)), malla.index)
ax.set_xticks(range(len(malla.columns)), [pd.Timestamp(c).strftime("%d/%m") for c in malla.columns])
ax.set_title("Series por semana y grupo muscular")
ax.grid(False)
for borde in ax.spines.values():
    borde.set_visible(False)
fig.colorbar(im, ax=ax, label="series", shrink=0.8)
plt.show()

consulta(con, "ultimo_dia_por_grupo")
""")

md("""
Lo que más salta a la vista: **no hay ninguna sesión de pierna desde el 29 de octubre.** Cuádriceps, isquios,
gemelo y aductores tienen dos sesiones en total y llevan más de un mes a cero, mientras que espalda y bíceps
rondan las 9 series semanales y pecho, tríceps y hombro están entre 4,7 y 6.

Aquí los datos detectan el problema pero no la causa: dejé de hacer pierna por un desgarro del tendón rotuliano,
que me curé con fisio y reposo. Sin ese contexto, cualquiera que viera solo los números pensaría que me la salto. Quitando la pierna, la parte de arriba sí va bien
repartida entre empuje (pecho, tríceps, hombro) y tirón (espalda, bíceps).

## 5. ¿Qué tal registro los datos?
""")

py("""
consulta(con, "registro_rir")
""")

md("""
Hasta mediados de noviembre apuntaba el RIR (las repeticiones que me quedan en reserva) en más de la mitad de las
series. **Desde el 16 de noviembre no lo he apuntado ninguna vez.** Sin RIR no se puede saber si una serie de
45 kg × 12 fue al límite o me sobraban 3 repeticiones, que es justo lo que haría falta para saber si el remo en
polea baja está estancado de verdad o solo me falta subir el peso.

En medidas solo hay 3 pesajes (53 kg el 21/10 y 55 kg el 23/11 y el 30/11), así que no da para relacionar peso
corporal y fuerza.

## Conclusiones

1. **Constancia buena**: 2-3 entrenos por semana sin fallar ninguna semana desde el 20 de octubre.
2. **Sin pierna desde el 29 de octubre**, por un desgarro del tendón rotuliano. En los datos aparece como el mayor desequilibrio, pero
   la explicación no está en ellos.
3. **Remo en polea baja estancado** con 45 kg × 12 durante 6 sesiones: toca subir el peso.
4. **Press banca** progresa por repeticiones con 50 kg; con 10 repeticiones ya toca probar con más peso.
5. **Volver a apuntar el RIR**, aunque sea en la última serie de cada ejercicio, para que estos análisis
   puedan distinguir entre estancarse y no apretar.

## Limitaciones

- 17 sesiones en 9 semanas: suficiente para ver patrones, poco para modelos. Por eso uso tendencias lineales y
  no un modelo de predicción.
- El 1RM estimado con Epley pierde precisión por encima de 10-12 repeticiones, y muchas de mis series están ahí.
  Sirve para comparar en el tiempo, no como un máximo real.
- Solo analizo lo que está registrado: un hueco en los datos no prueba que no entrenara.
""")

nb = nbf.v4.new_notebook()
nb["cells"] = celdas
nb["metadata"]["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
destino = Path(__file__).with_name("analisis.ipynb")
nbf.write(nb, destino)
print(f"Escrito {destino}")
