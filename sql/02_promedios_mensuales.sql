-- Consulta 2 (promedios): climatología mensual de cada estación en la normal 1991-2020.
-- Paso 1: promedio de cada mes calendario real (estación, año, mes), sólo si tiene suficientes días válidos.
-- Paso 2: promedio de esos meses a lo largo de los 30 años del período de referencia.
-- Promediar en dos pasos evita que un año con más días cargados pese más que otro.
-- anios_* indica en cuántos de los 30 años hubo un mes válido: TMAX y TMIN tienen muchos huecos
-- desde 2000, así que sus normales se apoyan sobre todo en la década de 1990.
WITH meses AS (
    SELECT
        estacion_id,
        anio,
        mes,
        CASE WHEN count(tavg) >= getvariable('min_dias_mes') THEN avg(tavg) END AS tavg_mes,
        CASE WHEN count(tmax) >= getvariable('min_dias_mes') THEN avg(tmax) END AS tmax_mes,
        CASE WHEN count(tmin) >= getvariable('min_dias_mes') THEN avg(tmin) END AS tmin_mes
    FROM clima
    WHERE anio BETWEEN getvariable('normal_desde') AND getvariable('normal_hasta')
    GROUP BY estacion_id, anio, mes
)
SELECT
    e.nombre                    AS estacion,
    m.mes,
    round(avg(m.tavg_mes), 1)   AS tavg_media,
    count(m.tavg_mes)           AS anios_tavg,
    round(avg(m.tmax_mes), 1)   AS tmax_media,
    count(m.tmax_mes)           AS anios_tmax,
    round(avg(m.tmin_mes), 1)   AS tmin_media,
    count(m.tmin_mes)           AS anios_tmin
FROM meses m
JOIN estaciones e USING (estacion_id)
GROUP BY e.nombre, e.orden, m.mes
ORDER BY e.orden, m.mes;
