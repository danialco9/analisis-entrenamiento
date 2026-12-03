-- ¿Apunto el RIR (repeticiones en reserva)? Sin él no se puede saber si una serie fue dura.
SELECT
    date_trunc('week', se.fecha)::DATE                                AS semana,
    count(*)                                                          AS series,
    round(100.0 * count(s.rir) / count(*), 0)                         AS pct_con_rir,
    round(avg(s.rir), 1)                                              AS rir_medio
FROM series s
JOIN sesiones se USING (sesion_id)
WHERE NOT s.calentamiento
GROUP BY 1
ORDER BY 1;
