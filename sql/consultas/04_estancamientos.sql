-- ¿En qué ejercicios llevo varias sesiones sin mejorar mi 1RM estimado?
WITH numeradas AS (
    SELECT
        *,
        row_number() OVER (PARTITION BY ejercicio ORDER BY fecha, sesion_id) AS n,
        max(e1rm_kg) OVER (PARTITION BY ejercicio)                         AS mejor_kg
    FROM v_mejor_serie
),
resumen AS (
    SELECT
        ejercicio,
        any_value(grupo)                                AS grupo,
        count(*)                                        AS sesiones,
        round(arg_min(e1rm_kg, n), 1)                   AS e1rm_inicial_kg,
        round(max(e1rm_kg), 1)                          AS e1rm_mejor_kg,
        round(arg_max(e1rm_kg, n), 1)                   AS e1rm_ultimo_kg,
        min(n) FILTER (WHERE e1rm_kg >= mejor_kg - 0.05) AS sesion_del_record,
        max(n)                                          AS ultima_sesion,
        arg_max(carga_kg, n)                            AS ultima_carga_kg,
        arg_max(reps, n)                                AS ultimas_reps
    FROM numeradas
    GROUP BY ejercicio
)
SELECT
    ejercicio,
    grupo,
    sesiones,
    e1rm_inicial_kg,
    e1rm_mejor_kg,
    e1rm_ultimo_kg,
    round(100 * (e1rm_mejor_kg - e1rm_inicial_kg) / e1rm_inicial_kg, 1) AS mejora_pct,
    ultima_sesion - sesion_del_record                                     AS sesiones_sin_mejorar,
    ultima_carga_kg,
    ultimas_reps
FROM resumen
ORDER BY sesiones_sin_mejorar DESC, sesiones DESC;
