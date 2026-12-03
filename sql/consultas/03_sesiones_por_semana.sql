-- ¿Cuántas veces entreno cada semana? Las semanas sin entrenar salen con 0.
WITH semanas AS (
    SELECT CAST(range AS DATE) AS semana
    FROM range(
        (SELECT min(date_trunc('week', fecha)) FROM sesiones)::TIMESTAMP,
        (SELECT max(date_trunc('week', fecha)) FROM sesiones)::TIMESTAMP + INTERVAL 1 DAY,
        INTERVAL 7 DAY
    )
)
SELECT
    s.semana,
    count(se.sesion_id) AS sesiones
FROM semanas s
LEFT JOIN sesiones se ON date_trunc('week', se.fecha) = s.semana
GROUP BY s.semana
ORDER BY s.semana;
