# Resultados del análisis

Generado por `python main.py`. Cada tabla está completa en el CSV del mismo nombre.

## Tiempos de respuesta (ms)

| consulta            |    ms |
|:--------------------|------:|
| calidad_datos       | 26.40 |
| promedios_mensuales | 21.30 |
| extremos_historicos | 19.20 |
| tendencia_decadas   | 21.10 |
| olas_de_calor       | 30.90 |
| nulos_no_aleatorios | 16.20 |

Promedios mensuales: 255.2 ms leyendo los CSV crudos contra 15.6 ms leyendo el Parquet (mediana de 5 corridas).

## 1. Calidad de datos

| estacion                | desde      | hasta      |   dias |   tmax_vacios |   tmin_vacios |   tavg_vacios |   descartados_flag_o_rango |   descartados_tmax_menor_tmin |   pct_tmax_valida |   pct_tmin_valida |   pct_tavg_valida |
|:------------------------|:-----------|:-----------|-------:|--------------:|--------------:|--------------:|---------------------------:|------------------------------:|------------------:|------------------:|------------------:|
| Salta Aero              | 1956-02-01 | 2025-08-24 |  24666 |          4675 |          1453 |          2639 |                          4 |                             0 |             81.00 |             94.10 |             89.30 |
| Córdoba Aero            | 1956-02-02 | 2025-08-24 |  25391 |          5595 |          2116 |          5113 |                          2 |                             0 |             78.00 |             91.70 |             79.90 |
| Mendoza Aero            | 1957-06-30 | 2025-08-24 |  24555 |          5284 |          1687 |          4356 |                         25 |                             0 |             78.50 |             93.00 |             82.30 |
| Buenos Aires Aeroparque | 1973-01-01 | 2025-08-24 |  18544 |         11511 |          5661 |             0 |                          3 |                             0 |             37.90 |             69.50 |            100.00 |
| Neuquén Aero            | 1956-08-01 | 2025-08-24 |  25022 |          4508 |          1354 |          3677 |                          3 |                             0 |             82.00 |             94.60 |             85.30 |
| Ushuaia Aero            | 1957-06-30 | 2025-08-24 |  15499 |          8299 |          5608 |             0 |                          2 |                             0 |             46.40 |             63.80 |            100.00 |

## 2. Temperatura media mensual (TAVG), normal 1991-2020 (°C)

| estacion                |   Ene |   Feb |   Mar |   Abr |   May |   Jun |   Jul |   Ago |   Sep |   Oct |   Nov |   Dic |
|:------------------------|------:|------:|------:|------:|------:|------:|------:|------:|------:|------:|------:|------:|
| Salta Aero              | 21.40 | 20.60 | 19.50 | 16.90 | 13.40 | 11.10 | 10.40 | 13.00 | 15.80 | 19.00 | 20.30 | 21.30 |
| Córdoba Aero            | 23.50 | 22.10 | 20.60 | 17.60 | 14.00 | 11.00 | 10.30 | 12.80 | 15.30 | 18.20 | 20.80 | 22.90 |
| Mendoza Aero            | 25.90 | 24.20 | 21.70 | 16.90 | 12.50 |  9.10 |  8.40 | 11.30 | 14.70 | 18.80 | 22.30 | 25.00 |
| Buenos Aires Aeroparque | 24.50 | 23.70 | 22.10 | 18.50 | 15.30 | 12.30 | 11.30 | 12.90 | 14.70 | 17.60 | 20.60 | 23.20 |
| Neuquén Aero            | 24.10 | 22.60 | 19.50 | 14.20 |  9.90 |  7.10 |  6.40 |  8.80 | 12.00 | 15.70 | 19.50 | 22.40 |
| Ushuaia Aero            |  9.60 |  9.50 |  8.40 |  6.20 |  4.20 |  2.10 |  2.00 |  2.90 |  4.40 |  6.20 |  7.60 |  8.70 |

## 3. Extremos históricos

| estacion                |   tmax_record | fecha_tmax_record   |   tmin_record | fecha_tmin_record   |   rango_absoluto |   dias_40_o_mas |   dias_con_helada |   pct_dias_helada |
|:------------------------|--------------:|:--------------------|--------------:|:--------------------|-----------------:|----------------:|------------------:|------------------:|
| Mendoza Aero            |         44.40 | 2003-01-30          |         -7.80 | 1976-07-10          |            52.20 |              32 |              1454 |              6.40 |
| Córdoba Aero            |         42.40 | 2011-12-22          |         -8.30 | 2017-07-17          |            50.70 |              23 |              1054 |              4.50 |
| Neuquén Aero            |         42.30 | 1980-01-21          |        -12.80 | 1961-06-13          |            55.10 |              30 |              3566 |             15.10 |
| Salta Aero              |         39.90 | 1972-11-28          |         -9.40 | 1966-08-05          |            49.30 |               0 |              1347 |              5.80 |
| Buenos Aires Aeroparque |         37.80 | 2013-12-27          |         -2.00 | 1977-07-16          |            39.80 |               0 |                 4 |              0.00 |
| Ushuaia Aero            |         27.50 | 2004-02-09          |        -13.90 | 1958-06-18          |            41.40 |               0 |              2106 |             21.30 |

## 4. Temperatura media (TAVG) por década: última década vs. la primera

| estacion                | primera_decada   | ultima_decada   |   tavg |   cambio_vs_primera_decada |
|:------------------------|:-----------------|:----------------|-------:|---------------------------:|
| Salta Aero              | 1980s            | 2010s           |  17.15 |                       0.49 |
| Córdoba Aero            | 1980s            | 2010s           |  17.34 |                      -0.06 |
| Mendoza Aero            | 1980s            | 2010s           |  17.80 |                       0.57 |
| Buenos Aires Aeroparque | 1990s            | 2010s           |  18.36 |                       0.49 |
| Neuquén Aero            | 1980s            | 2010s           |  15.40 |                       0.35 |
| Ushuaia Aero            | 1990s            | 2010s           |   6.08 |                       0.18 |

## 5. Olas de calor por verano, por década

| estacion                |   1980s |   1990s |   2000s |   2010s |
|:------------------------|--------:|--------:|--------:|--------:|
| Salta Aero              |    0.20 |    0.31 |    0.70 |    1.50 |
| Córdoba Aero            |    0.80 |    0.50 |    0.80 |    1.10 |
| Mendoza Aero            |    0.70 |    0.60 |    0.60 |    1.80 |
| Buenos Aires Aeroparque |    1.03 |    0.63 |    0.50 |    1.10 |
| Neuquén Aero            |    0.53 |    0.51 |    0.80 |    1.30 |
| Ushuaia Aero            |    1.38 |    0.38 |    0.90 |    0.50 |

## 6. Nulos no aleatorios: TAVG de los días con y sin TMAX

| estacion                | decada   |   pct_dias_sin_tmax |   tavg_dias_con_tmax |   tavg_dias_sin_tmax |   diferencia |
|:------------------------|:---------|--------------------:|---------------------:|---------------------:|-------------:|
| Salta Aero              | 2000s    |               30.60 |                17.03 |                16.82 |        -0.21 |
| Salta Aero              | 2010s    |               54.60 |                17.09 |                17.16 |         0.07 |
| Salta Aero              | 2020s    |               55.70 |                17.43 |                17.48 |         0.04 |
| Córdoba Aero            | 1980s    |                6.70 |                17.14 |                22.13 |         4.99 |
| Córdoba Aero            | 2000s    |               31.10 |                17.27 |                18.01 |         0.75 |
| Córdoba Aero            | 2010s    |               54.70 |                16.85 |                17.70 |         0.86 |
| Córdoba Aero            | 2020s    |               52.70 |                17.03 |                17.39 |         0.36 |
| Mendoza Aero            | 2000s    |               31.30 |                17.59 |                17.05 |        -0.53 |
| Mendoza Aero            | 2010s    |               54.20 |                17.98 |                17.59 |        -0.39 |
| Mendoza Aero            | 2020s    |               53.50 |                17.83 |                18.06 |         0.23 |
| Buenos Aires Aeroparque | 1980s    |               71.30 |                17.79 |                17.98 |         0.19 |
| Buenos Aires Aeroparque | 1990s    |               64.00 |                17.35 |                17.93 |         0.58 |
| Buenos Aires Aeroparque | 2000s    |               50.40 |                17.53 |                18.36 |         0.83 |
| Buenos Aires Aeroparque | 2010s    |               49.40 |                17.84 |                18.83 |         0.99 |
| Buenos Aires Aeroparque | 2020s    |               48.50 |                17.78 |                18.53 |         0.75 |
| Neuquén Aero            | 2000s    |               25.40 |                15.08 |                15.21 |         0.13 |
| Neuquén Aero            | 2010s    |               50.40 |                15.23 |                15.49 |         0.27 |
| Neuquén Aero            | 2020s    |               50.90 |                15.44 |                15.85 |         0.42 |
| Ushuaia Aero            | 1980s    |               70.50 |                 5.90 |                 6.92 |         1.03 |
| Ushuaia Aero            | 1990s    |               48.00 |                 5.41 |                 6.04 |         0.63 |
| Ushuaia Aero            | 2000s    |               51.20 |                 5.61 |                 6.37 |         0.76 |
| Ushuaia Aero            | 2010s    |               50.00 |                 5.48 |                 6.65 |         1.17 |
| Ushuaia Aero            | 2020s    |               53.40 |                 5.47 |                 6.98 |         1.50 |
