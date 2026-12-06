-- Consulta 4 (promedios + funciones de ventana): ¿se calentaron las estaciones década a década?
-- Usa TAVG, la única temperatura completa y con una definición estable en 1980-2019.
-- Un año cuenta sólo si sus 12 meses tienen cobertura suficiente: si no, un año al que le faltan
-- los inviernos parecería más cálido de lo que fue. Una década cuenta si tiene al menos 5 años válidos.
-- Ventanas: LAG compara cada década con la anterior; FIRST_VALUE, con la primera de la serie.
WITH meses AS (
    SELECT estacion_id, anio, mes, avg(tavg) AS tavg_mes
    FROM clima
    WHERE anio BETWEEN getvariable('decada_desde') AND getvariable('decada_hasta')
    GROUP BY estacion_id, anio, mes
    HAVING count(tavg) >= getvariable('min_dias_mes')
),
anios AS (
    SELECT estacion_id, anio, avg(tavg_mes) AS tavg_anio
    FROM meses
    GROUP BY estacion_id, anio
    HAVING count(*) >= getvariable('min_meses_anio')
),
decadas AS (
    SELECT
        estacion_id,
        (anio // 10) * 10   AS decada,
        avg(tavg_anio)      AS tavg_decada,
        count(*)            AS anios_validos
    FROM anios
    GROUP BY estacion_id, decada
    HAVING count(*) >= getvariable('min_anios_decada')
)
SELECT
    e.nombre                                                        AS estacion,
    d.decada || 's'                                                 AS decada,
    d.anios_validos,
    round(d.tavg_decada, 2)                                         AS tavg,
    round(d.tavg_decada - lag(d.tavg_decada) OVER w, 2)             AS cambio_vs_decada_anterior,
    round(d.tavg_decada - first_value(d.tavg_decada) OVER w, 2)     AS cambio_vs_primera_decada,
    first_value(d.decada) OVER w || 's'                             AS primera_decada
FROM decadas d
JOIN estaciones e USING (estacion_id)
WINDOW w AS (PARTITION BY d.estacion_id ORDER BY d.decada)
ORDER BY e.orden, d.decada;
