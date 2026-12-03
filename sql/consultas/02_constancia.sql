-- ¿Cuántos días pasan entre un entreno y el siguiente?
SELECT
    sesion_id,
    fecha,
    rutina,
    date_diff('day', lag(fecha) OVER (ORDER BY fecha, sesion_id), fecha) AS dias_desde_anterior
FROM sesiones
ORDER BY fecha, sesion_id;
