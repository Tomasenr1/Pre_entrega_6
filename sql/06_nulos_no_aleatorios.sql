-- Consulta 6 (filtrado complejo): ¿los nulos de TMAX son aleatorios?
-- Compara la TAVG (casi completa) de los días en que falta TMAX con la de los días en que está.
-- Si los nulos fueran aleatorios, ambos promedios serían parecidos. Una diferencia positiva indica
-- que faltan sobre todo días cálidos: promediar sólo los días con dato subestima la temperatura, y
-- imputar con la media empeoraría el sesgo. Se mira por década porque el problema aparece desde 2000.
WITH base AS (
    SELECT estacion_id, (anio // 10) * 10 AS decada, tmax IS NULL AS falta_tmax, tavg
    FROM clima
    WHERE tavg IS NOT NULL AND anio BETWEEN getvariable('decada_desde') AND getvariable('decada_hasta') + 10
)
SELECT
    e.nombre                                                        AS estacion,
    b.decada || 's'                                                 AS decada,
    round(100.0 * count(*) FILTER (WHERE b.falta_tmax) / count(*), 1) AS pct_dias_sin_tmax,
    round(avg(b.tavg) FILTER (WHERE NOT b.falta_tmax), 2)           AS tavg_dias_con_tmax,
    round(avg(b.tavg) FILTER (WHERE b.falta_tmax), 2)               AS tavg_dias_sin_tmax,
    round(avg(b.tavg) FILTER (WHERE b.falta_tmax)
          - avg(b.tavg) FILTER (WHERE NOT b.falta_tmax), 2)         AS diferencia
FROM base b
JOIN estaciones e USING (estacion_id)
GROUP BY e.nombre, e.orden, b.decada
-- Sólo décadas con suficientes nulos como para comparar (al menos 5 % de días sin TMAX)
HAVING count(*) FILTER (WHERE b.falta_tmax) >= 0.05 * count(*)
ORDER BY e.orden, b.decada;
