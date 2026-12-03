-- ¿Cuánto he entrenado en total?
SELECT
    count(DISTINCT sesion_id)                          AS sesiones,
    count(*)                                           AS series,
    round(sum(volumen_kg))                             AS volumen_kg,
    min(fecha)                                         AS primera,
    max(fecha)                                         AS ultima,
    count(DISTINCT semana)                             AS semanas_con_entreno,
    date_diff('week', min(semana), max(semana)) + 1    AS semanas_totales
FROM v_series;
