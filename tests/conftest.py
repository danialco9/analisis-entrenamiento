import io

import pytest

from gym_analisis import cargar, crear_base

# Un mes inventado, con los mismos fallos que aparecen en los datos reales:
# una sesión sin rutina, una serie a 0 kg en máquina, un calentamiento, fondos con el propio cuerpo,
# espacios de más en el nombre de la rutina y una serie duplicada.
ENTRENOS = """﻿fecha;hora;rutina;ejercicio;serie;calentamiento;kg;reps;rir;notas
2026-01-05;18:00;;Press banca con barra;1;no;40;10;2;
2026-01-05;18:00;;Press banca con barra;2;no;40;10;2;
2026-01-07;18:00;Pecho , tríceps;Press banca con barra;1;sí;20;10;;
2026-01-07;18:00;Pecho , tríceps;Press banca con barra;2;no;40;12;1;
2026-01-07;18:00;Pecho , tríceps;Fondos en paralelas para tríceps;1;no;0;10;1;
2026-01-09;17:30;Pierna;Prensa de piernas;1;no;100;10;2;
2026-01-09;17:30;Pierna;Prensa de piernas;2;no;0;10;;
2026-01-14;18:00;Pecho , tríceps;Press banca con barra;1;no;42,5;10;1;
2026-01-14;18:00;Pecho , tríceps;Press banca con barra;1;no;42,5;10;1;
2026-01-21;18:00;Pecho , tríceps;Press banca con barra;1;no;42,5;10;;
2026-01-28;18:00;Pecho , tríceps;Press banca con barra;1;no;42,5;10;;
2026-01-28;18:00;Pecho , tríceps;Ejercicio inventado;1;no;10;10;;
"""

MEDIDAS = """﻿fecha;peso_kg;grasa_pct;cintura_cm;pecho_cm;brazo_cm;muslo_cm;notas
2026-01-06;70;;;;;;
2026-01-20;72;;;;;;
"""


@pytest.fixture
def datos():
    return cargar(io.StringIO(ENTRENOS), io.StringIO(MEDIDAS))


@pytest.fixture
def con(datos):
    conexion = crear_base(datos)
    yield conexion
    conexion.close()
