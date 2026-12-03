-- ¿Cuándo entrené cada grupo muscular por última vez (como músculo principal)?
SELECT
    grupo,
    max(fecha)                                            AS ultimo_dia,
    date_diff('day', max(fecha), (SELECT max(fecha) FROM sesiones)) AS dias_sin_entrenar,
    count(DISTINCT sesion_id)                             AS sesiones
FROM v_series
GROUP BY grupo
ORDER BY dias_sin_entrenar DESC;
