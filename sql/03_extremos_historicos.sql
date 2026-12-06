-- Consulta 3 (máximos y mínimos históricos por estación).
-- arg_max / arg_min devuelven la fecha en la que se dio el extremo sin una subconsulta extra.
-- También cuenta días extremos sobre toda la serie (filtros con FILTER).
SELECT
    e.nombre                                         AS estacion,
    max(c.tmax)                                      AS tmax_record,
    arg_max(c.fecha, c.tmax)                         AS fecha_tmax_record,
    min(c.tmin)                                      AS tmin_record,
    arg_min(c.fecha, c.tmin)                         AS fecha_tmin_record,
    round(max(c.tmax) - min(c.tmin), 1)              AS rango_absoluto,
    count(*) FILTER (WHERE c.tmax >= 40)             AS dias_40_o_mas,
    count(*) FILTER (WHERE c.tmin < 0)               AS dias_con_helada,
    round(100.0 * count(*) FILTER (WHERE c.tmin < 0)
          / nullif(count(c.tmin), 0), 1)             AS pct_dias_helada
FROM clima c
JOIN estaciones e USING (estacion_id)
GROUP BY e.nombre, e.orden
ORDER BY tmax_record DESC;
