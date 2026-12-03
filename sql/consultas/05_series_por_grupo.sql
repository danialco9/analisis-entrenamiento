-- ¿Cuántas series semanales le doy a cada grupo muscular, de media?
SELECT
    grupo,
    round(avg(series), 1)                    AS media_semanal,
    max(series)                              AS max_semanal,
    count(*) FILTER (WHERE series = 0)       AS semanas_a_cero,
    count(*)                                 AS semanas
FROM v_series_semana_grupo
GROUP BY grupo
ORDER BY media_semanal DESC;
