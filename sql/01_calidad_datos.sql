-- Consulta 1 (conteos): calidad y cobertura de la serie por estación.
-- Cuántos días hay, cuántas temperaturas faltan y cuántas se descartaron en la limpieza.
SELECT
    e.nombre                                                AS estacion,
    min(c.fecha)                                            AS desde,
    max(c.fecha)                                            AS hasta,
    count(*)                                                AS dias,
    count(*) FILTER (WHERE c.tmax_vacio)                    AS tmax_vacios,
    count(*) FILTER (WHERE c.tmin_vacio)                    AS tmin_vacios,
    count(*) FILTER (WHERE c.tavg_vacio)                    AS tavg_vacios,
    count(*) FILTER (WHERE c.descartado_calidad)            AS descartados_flag_o_rango,
    count(*) FILTER (WHERE c.descartado_inconsistente)      AS descartados_tmax_menor_tmin,
    round(100.0 * count(c.tmax) / count(*), 1)              AS pct_tmax_valida,
    round(100.0 * count(c.tmin) / count(*), 1)              AS pct_tmin_valida,
    round(100.0 * count(c.tavg) / count(*), 1)              AS pct_tavg_valida
FROM clima c
JOIN estaciones e USING (estacion_id)
GROUP BY e.nombre, e.orden
ORDER BY e.orden;
