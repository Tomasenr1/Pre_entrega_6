-- Limpieza de la serie diaria. Lee la tabla virtual clima_raw (los CSV tal como vienen de NOAA)
-- y deja una fila por estación y día, con temperaturas en °C y la razón de cada dato descartado.
--
-- Reglas sobre las temperaturas (TMAX, TMIN, TAVG):
--   1. Celda vacía                                  -> nulo.
--   2. Con flag de calidad de NOAA (QFLAG no vacío) -> nulo: el dato no pasó el control de NOAA.
--   3. Fuera del rango plausible                    -> nulo.
--   4. TMAX menor que TMIN el mismo día             -> ambas a nulo: no se sabe cuál de las dos está mal.
--
-- Los nulos NO se rellenan. Inventar una máxima o una mínima diaria crearía extremos falsos, y desde
-- 2000 los días sin TMAX/TMIN son más cálidos que el resto (ver consulta 06): imputarlos con un
-- promedio bajaría artificialmente la temperatura reciente. Cada agregado exige cobertura mínima.
--
-- La temperatura media (tavg) es la TAVG de NOAA, sin mezclarla con (TMAX + TMIN) / 2: son dos
-- definiciones distintas (promedio horario vs. promedio de extremos) y combinarlas según qué dato
-- haya cada día genera tendencias falsas. (TMAX + TMIN) / 2 queda aparte, sólo como referencia.

CREATE OR REPLACE VIEW clima_limpio AS
WITH tipado AS (
    SELECT
        STATION                                         AS estacion_id,
        CAST(DATE AS DATE)                              AS fecha,
        TRY_CAST(trim(TMAX) AS INTEGER) / 10.0          AS tmax_crudo,   -- NOAA: décimas de °C
        TRY_CAST(trim(TMIN) AS INTEGER) / 10.0          AS tmin_crudo,
        TRY_CAST(trim(TAVG) AS INTEGER) / 10.0          AS tavg_crudo,
        TRY_CAST(trim(PRCP) AS INTEGER) / 10.0          AS prcp_mm,      -- NOAA: décimas de mm
        -- El campo *_ATTRIBUTES es "MFLAG,QFLAG,SFLAG"; el segundo es el flag de calidad.
        coalesce(split_part(TMAX_ATTRIBUTES, ',', 2), '') <> '' AS tmax_flag,
        coalesce(split_part(TMIN_ATTRIBUTES, ',', 2), '') <> '' AS tmin_flag,
        coalesce(split_part(TAVG_ATTRIBUTES, ',', 2), '') <> '' AS tavg_flag
    FROM clima_raw
),
filtrado AS (
    SELECT
        *,
        CASE WHEN tmax_flag OR tmax_crudo NOT BETWEEN getvariable('temp_min_plausible')
                                                  AND getvariable('temp_max_plausible')
             THEN NULL ELSE tmax_crudo END AS tmax_ok,
        CASE WHEN tmin_flag OR tmin_crudo NOT BETWEEN getvariable('temp_min_plausible')
                                                  AND getvariable('temp_max_plausible')
             THEN NULL ELSE tmin_crudo END AS tmin_ok,
        CASE WHEN tavg_flag OR tavg_crudo NOT BETWEEN getvariable('temp_min_plausible')
                                                  AND getvariable('temp_max_plausible')
             THEN NULL ELSE tavg_crudo END AS tavg_ok
    FROM tipado
),
consistente AS (
    SELECT *, coalesce(tmax_ok < tmin_ok, false) AS inconsistente
    FROM filtrado
)
SELECT
    estacion_id,
    fecha,
    CAST(year(fecha) AS SMALLINT)                                  AS anio,
    CAST(month(fecha) AS TINYINT)                                  AS mes,
    CASE WHEN inconsistente THEN NULL ELSE tmax_ok END             AS tmax,
    CASE WHEN inconsistente THEN NULL ELSE tmin_ok END             AS tmin,
    tavg_ok                                                        AS tavg,
    CASE WHEN NOT inconsistente THEN (tmax_ok + tmin_ok) / 2 END   AS tmedia_minmax,
    prcp_mm,
    -- Trazabilidad: por qué falta cada dato
    tmax_crudo IS NULL                                             AS tmax_vacio,
    tmin_crudo IS NULL                                             AS tmin_vacio,
    tavg_crudo IS NULL                                             AS tavg_vacio,
    (tmax_crudo IS NOT NULL AND tmax_ok IS NULL)
        OR (tmin_crudo IS NOT NULL AND tmin_ok IS NULL)
        OR (tavg_crudo IS NOT NULL AND tavg_ok IS NULL)            AS descartado_calidad,
    inconsistente                                                  AS descartado_inconsistente
FROM consistente
-- Si una fecha viniera repetida para una estación, se conserva una sola fila.
QUALIFY row_number() OVER (PARTITION BY estacion_id, fecha ORDER BY tavg DESC NULLS LAST) = 1;
