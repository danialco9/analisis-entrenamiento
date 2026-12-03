-- Series de trabajo con su fecha, grupo y 1RM estimado (fórmula de Epley: kg × (1 + reps / 30)).
CREATE VIEW v_series AS
SELECT
    s.serie_id,
    s.sesion_id,
    se.fecha,
    date_trunc('week', se.fecha)::DATE AS semana,
    se.rutina,
    s.ejercicio,
    e.grupo,
    e.tipo,
    s.serie,
    s.carga_kg::DOUBLE AS carga_kg,
    s.reps,
    s.rir::DOUBLE AS rir,
    s.carga_kg::DOUBLE * s.reps AS volumen_kg,
    s.carga_kg::DOUBLE * (1 + s.reps / 30.0) AS e1rm_kg
FROM series s
JOIN sesiones se USING (sesion_id)
JOIN ejercicios e USING (ejercicio)
WHERE s.valida;

-- La mejor serie de cada ejercicio en cada sesión (la de mayor 1RM estimado).
CREATE VIEW v_mejor_serie AS
SELECT
    sesion_id,
    fecha,
    ejercicio,
    grupo,
    max(e1rm_kg)                      AS e1rm_kg,
    arg_max(carga_kg, e1rm_kg)        AS carga_kg,
    arg_max(reps, e1rm_kg)            AS reps,
    max(carga_kg)                     AS carga_max_kg,
    count(*)                          AS series,
    sum(volumen_kg)                   AS volumen_kg
FROM v_series
GROUP BY sesion_id, fecha, ejercicio, grupo;

-- Récords: sesiones en las que el 1RM estimado de un ejercicio supera todo lo anterior.
CREATE VIEW v_records AS
WITH acumulado AS (
    SELECT
        *,
        max(e1rm_kg) OVER (
            PARTITION BY ejercicio ORDER BY fecha, sesion_id
            ROWS BETWEEN UNBOUNDED PRECEDING AND 1 PRECEDING
        ) AS mejor_anterior_kg
    FROM v_mejor_serie
)
SELECT
    fecha,
    ejercicio,
    grupo,
    carga_kg,
    reps,
    round(e1rm_kg, 1) AS e1rm_kg,
    round(e1rm_kg - mejor_anterior_kg, 1) AS mejora_kg
FROM acumulado
WHERE mejor_anterior_kg IS NOT NULL AND e1rm_kg > mejor_anterior_kg + 0.05;

-- Series semanales por grupo muscular. Cada serie cuenta 1 para el músculo principal
-- y 0,5 para cada secundario, que es como se suele contar el trabajo indirecto.
CREATE VIEW v_series_semana_grupo AS
WITH aportes AS (
    SELECT semana, grupo, 1.0 AS series FROM v_series
    UNION ALL
    SELECT v.semana, sec.grupo, 0.5 FROM v_series v
    JOIN ejercicio_secundarios sec USING (ejercicio)
),
semanas AS (
    SELECT CAST(range AS DATE) AS semana
    FROM range(
        (SELECT min(semana) FROM v_series)::TIMESTAMP,
        (SELECT max(semana) FROM v_series)::TIMESTAMP + INTERVAL 1 DAY,
        INTERVAL 7 DAY
    )
),
grupos AS (SELECT DISTINCT grupo FROM aportes)
SELECT
    s.semana,
    g.grupo,
    coalesce(sum(a.series), 0) AS series
FROM semanas s
CROSS JOIN grupos g
LEFT JOIN aportes a ON a.semana = s.semana AND a.grupo = g.grupo
GROUP BY s.semana, g.grupo;
