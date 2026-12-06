-- Consulta 5 (filtrado complejo + ventanas): olas de calor de verano por estación y década.
-- Ola de calor = al menos 3 días SEGUIDOS de diciembre a febrero con TAVG por encima del percentil 90
-- de los veranos 1991-2020 de esa misma estación (cada ciudad tiene su propio umbral).
-- Se usa TAVG y no TMAX porque desde 2000 faltan muchas TMAX justo en los días más cálidos
-- (consulta 06): con TMAX, las olas recientes quedarían subcontadas.
-- Los días seguidos se detectan con la técnica "gaps and islands": en una racha consecutiva,
-- fecha - row_number() da siempre el mismo valor. Un día sin dato corta la racha (criterio conservador).
WITH verano AS (
    SELECT estacion_id, fecha, anio, tavg
    FROM clima
    WHERE mes IN (12, 1, 2) AND tavg IS NOT NULL
),
umbral AS (
    SELECT estacion_id, quantile_cont(tavg, getvariable('ola_percentil')) AS umbral
    FROM verano
    WHERE anio BETWEEN getvariable('normal_desde') AND getvariable('normal_hasta')
    GROUP BY estacion_id
),
dias_calurosos AS (
    SELECT
        v.estacion_id,
        v.fecha,
        v.fecha - CAST(row_number() OVER (PARTITION BY v.estacion_id ORDER BY v.fecha) AS INTEGER) AS isla
    FROM verano v
    JOIN umbral u USING (estacion_id)
    WHERE v.tavg > u.umbral
),
olas AS (
    SELECT estacion_id, min(fecha) AS inicio, count(*) AS duracion
    FROM dias_calurosos
    GROUP BY estacion_id, isla
    HAVING count(*) >= getvariable('ola_min_dias')
),
cobertura AS (
    -- Días de verano con dato por década, para comparar décadas con distinta cantidad de datos.
    SELECT estacion_id, (anio // 10) * 10 AS decada, count(*) AS dias_verano_con_dato
    FROM verano
    GROUP BY estacion_id, decada
)
SELECT
    e.nombre                                                       AS estacion,
    round(u.umbral, 1)                                             AS umbral_tavg_p90,
    c.decada || 's'                                                AS decada,
    c.dias_verano_con_dato,
    count(o.inicio)                                                AS olas,
    CAST(coalesce(sum(o.duracion), 0) AS INTEGER)                  AS dias_en_ola,
    max(o.duracion)                                                AS ola_mas_larga_dias,
    -- 90 días = un verano completo con datos
    round(count(o.inicio) / (c.dias_verano_con_dato / 90.0), 2)    AS olas_por_verano
FROM cobertura c
JOIN estaciones e USING (estacion_id)
JOIN umbral u USING (estacion_id)
LEFT JOIN olas o
       ON o.estacion_id = c.estacion_id AND (year(o.inicio) // 10) * 10 = c.decada
WHERE c.decada BETWEEN getvariable('decada_desde') AND getvariable('decada_hasta')
  AND c.dias_verano_con_dato >= 90 * getvariable('min_anios_decada')
GROUP BY e.nombre, e.orden, u.umbral, c.decada, c.dias_verano_con_dato
ORDER BY e.orden, c.decada;
