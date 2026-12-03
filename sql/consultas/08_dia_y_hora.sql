-- ¿Qué días y a qué hora entreno?
SELECT
    isodow(fecha)                                   AS dia_num,
    ['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes', 'Sábado', 'Domingo'][isodow(fecha)] AS dia,
    count(*)                                        AS sesiones,
    count(*) FILTER (WHERE hora < '14:00')          AS por_la_manana,
    count(*) FILTER (WHERE hora >= '14:00')         AS por_la_tarde
FROM sesiones
GROUP BY 1, 2
ORDER BY 1;
