# Pre-Entrega 6: análisis de datos meteorológicos con DuckDB y SQL

Proyecto del curso **Data Science II (Coderhouse)**. Análisis de series diarias de temperatura de seis
estaciones argentinas (**NOAA GHCN-Daily**) con **DuckDB** como motor analítico embebido: las consultas SQL
corren directamente sobre los archivos CSV y Parquet, sin cargar nada en una base de datos tradicional y sin
generar archivos `.duckdb`.

| | |
|---|---|
| Fuente | [NOAA GHCN-Daily](https://www.ncei.noaa.gov/products/land-based-station/global-historical-climatology-network-daily), un CSV por estación ([ejemplo](https://www.ncei.noaa.gov/data/global-historical-climatology-network-daily/access/AR000087344.csv)) |
| Estaciones | Salta, Córdoba, Mendoza, Buenos Aires (Aeroparque), Neuquén y Ushuaia |
| Volumen | 133.677 registros diarios, de 1956 a agosto de 2025 (16 MB de CSV) |
| Variables | `TMAX`, `TMIN`, `TAVG` (en décimas de °C en el original) y `PRCP` |
| Salida | `data/processed/clima_diario.parquet` (0,7 MB) y los resultados en `results/` |

## Estructura del repositorio

```
.
├── main.py                       # Ejecución: datos -> tabla virtual -> limpieza -> consultas -> resultados
├── src/
│   ├── config.py                 # Estaciones, URLs, rutas y reglas de limpieza/análisis
│   ├── extract.py                # Descarga de los CSV de NOAA (o sus URLs para el modo --remote)
│   ├── database.py               # Conexión DuckDB en memoria, vistas sobre CSV/Parquet, tiempos
│   └── report.py                 # Resultados a CSV, tiempos a JSON y resumen en Markdown
├── sql/
│   ├── 00_limpieza.sql           # Tipado, nulos, flags de calidad, inconsistencias
│   ├── 01_calidad_datos.sql      # Conteos de cobertura y nulos por estación
│   ├── 02_promedios_mensuales.sql
│   ├── 03_extremos_historicos.sql
│   ├── 04_tendencia_decadas.sql  # Funciones de ventana (LAG, FIRST_VALUE)
│   ├── 05_olas_de_calor.sql      # Filtrado complejo: rachas de días seguidos (gaps and islands)
│   └── 06_nulos_no_aleatorios.sql
├── tests/test_pipeline.py        # 11 tests offline con CSV sintéticos en formato NOAA
├── data/
│   ├── raw/                      # CSV originales (se descargan solos; excluidos por .gitignore)
│   └── processed/                # Parquet limpio
├── results/                      # Un CSV por consulta, tiempos.json y resultados.md
├── requirements.txt
└── README.md
```

Las consultas están en archivos `.sql` separados del código Python: se pueden leer, revisar y ejecutar solas
(por ejemplo desde la CLI de DuckDB) y el Python sólo se ocupa de orquestar.

## Instalación

Requiere **Python 3.10 o superior**.

```bash
git clone https://github.com/Tomasenr1/Pre_entrega_6.git
cd Pre_entrega_6

python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
```

## Ejecución

```bash
python main.py
```

| Opción | Qué hace |
|---|---|
| `python main.py` | Descarga los 6 CSV a `data/raw/` la primera vez (16 MB) y los reutiliza después |
| `python main.py --force` | Vuelve a descargar los CSV |
| `python main.py --remote` | No descarga nada: DuckDB lee los CSV directamente desde la URL de NOAA (extensión `httpfs`) |

Salida esperada:

```
INFO    | CSV -> Parquet: 133677 filas limpias en 634 ms (data\processed\clima_diario.parquet, 0.69 MB)
INFO    | calidad_datos             6 filas en   26.4 ms
INFO    | promedios_mensuales      72 filas en   21.3 ms
INFO    | extremos_historicos       6 filas en   19.2 ms
INFO    | tendencia_decadas        22 filas en   21.1 ms
INFO    | olas_de_calor            24 filas en   30.9 ms
INFO    | nulos_no_aleatorios      23 filas en   16.2 ms
INFO    | Promedios mensuales: CSV crudo 255.2 ms | Parquet 15.6 ms
INFO    | Resultados: results\resultados.md y los CSV de results
```

Tests (no necesitan internet):

```bash
python -m pytest -q
```

Códigos de salida: `0` OK, `1` falló la descarga, `2` falló una consulta.

## Cómo funciona

### 1. Tabla virtual sobre los archivos

DuckDB corre **en memoria** (`duckdb.connect(":memory:")`), dentro del mismo proceso de Python. Los CSV se
registran como una vista, sin importarlos a ninguna tabla:

```sql
CREATE VIEW clima_raw AS
SELECT * FROM read_csv(['data/raw/AR000087344.csv', ...],
                       header = true, union_by_name = true, all_varchar = true);
```

- `union_by_name`: no todas las estaciones traen las mismas columnas (algunas tienen `SNWD`), así que se
  alinean por nombre.
- `all_varchar`: la vista expone el dato crudo tal cual; los tipos se asignan en la limpieza.
- Con `--remote`, la lista son URLs `https://...` y DuckDB las lee por HTTP sin descargarlas a disco.

### 2. Limpieza (`sql/00_limpieza.sql`) y Parquet

| Problema | Tratamiento |
|---|---|
| Temperaturas en décimas de °C y como texto con espacios (`"  286"`) | `TRY_CAST(trim(TMAX) AS INTEGER) / 10.0` |
| Celda vacía | Queda nula. **No se imputa** |
| Flag de calidad de NOAA (`QFLAG`, segundo campo de `*_ATTRIBUTES`) | El dato no pasó el control de NOAA: se pasa a nulo |
| Valor fuera de -40 °C a 50 °C | Se pasa a nulo |
| `TMAX < TMIN` el mismo día | Las dos a nulo (no se sabe cuál está mal) |
| Fecha repetida para una estación | Se conserva una fila (`QUALIFY row_number() ...`) |

Cada fila guarda **por qué** le falta un dato (`tmax_vacio`, `descartado_calidad`, `descartado_inconsistente`).
El resultado se exporta con `COPY ... TO 'clima_diario.parquet' (FORMAT parquet)` directamente desde DuckDB,
sin pasar por Pandas, y las consultas analíticas leen ese Parquet a través de la vista `clima`.

**Por qué no se rellenan los nulos.** Una máxima o mínima diaria inventada crea extremos falsos. Además, la
consulta 6 muestra que en varias estaciones los días sin `TMAX` son **más cálidos** que el resto (hasta 1,5 °C
en Ushuaia y 1 °C en Aeroparque): los nulos no son aleatorios, así que imputarlos con un promedio bajaría
artificialmente la temperatura reciente. En lugar de imputar, cada agregado exige cobertura mínima: un mes
entra si tiene al menos 20 días válidos, un año si sus 12 meses son válidos y una década si tiene 5 años válidos.

**Por qué la temperatura media es `TAVG` y no `(TMAX + TMIN) / 2`.** Son dos mediciones distintas: `TAVG` es el
promedio de las lecturas horarias y `(TMAX + TMIN) / 2` el promedio de los extremos. Una primera versión las
combinaba (usando la segunda cuando faltaba la primera) y producía tendencias falsas, porque la proporción de
cada una cambia con los años. Por eso el análisis usa sólo `TAVG`, que está completa desde los años 80, y deja
`tmedia_minmax` aparte como referencia. Por el mismo motivo, en Buenos Aires se usa Aeroparque y no el
Observatorio: el Observatorio tiene datos desde 1908, pero le falta `TAVG` entre 1980 y 2010.

### 3. Consultas analíticas

| # | Archivo | Tipo | Qué responde |
|---|---|---|---|
| 1 | `01_calidad_datos.sql` | Conteos con `FILTER` | Cobertura y nulos por estación |
| 2 | `02_promedios_mensuales.sql` | Promedios en dos niveles | Temperatura media de cada mes en la normal 1991-2020 |
| 3 | `03_extremos_historicos.sql` | `max`/`min` con `arg_max`/`arg_min` | Récord de calor y de frío de cada estación y su fecha |
| 4 | `04_tendencia_decadas.sql` | Ventanas `LAG` y `FIRST_VALUE` | Cuánto cambió la temperatura media década a década |
| 5 | `05_olas_de_calor.sql` | Percentiles + *gaps and islands* | Cuántas olas de calor hubo por verano en cada década |
| 6 | `06_nulos_no_aleatorios.sql` | Comparación filtrada | Si los días sin `TMAX` son distintos de los días con dato |

Las reglas (umbral de días, período de referencia, percentil de ola de calor) están en `src/config.py` y llegan
a SQL como variables de DuckDB (`SET VARIABLE` / `getvariable()`), sin armar el SQL concatenando strings.

## Resultados

Todas las tablas completas están en [`results/resultados.md`](results/resultados.md) y en un CSV por consulta.

### Tiempos de respuesta

Medidos en una notebook con Windows 10 (los valores cambian según el equipo):

| Paso | Tiempo |
|---|---|
| Leer los 6 CSV (16 MB), limpiar y escribir el Parquet | 634 ms |
| Cada consulta analítica sobre el Parquet | 16 a 31 ms |
| Promedios mensuales leyendo los CSV crudos (parseo + limpieza en cada corrida) | 255,2 ms |
| La misma consulta leyendo el Parquet | **15,6 ms (16 veces más rápido)** |

Los tiempos de comparación son la mediana de 5 corridas. El Parquet ocupa 0,7 MB contra 16 MB de los CSV
porque guarda sólo las columnas necesarias, con tipos y comprimidas (zstd).

### Temperatura media mensual, normal 1991-2020 (°C)

| Estación | Ene | Feb | Mar | Abr | May | Jun | Jul | Ago | Sep | Oct | Nov | Dic |
|:--|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|--:|
| Salta Aero | 21,4 | 20,6 | 19,5 | 16,9 | 13,4 | 11,1 | 10,4 | 13,0 | 15,8 | 19,0 | 20,3 | 21,3 |
| Córdoba Aero | 23,5 | 22,1 | 20,6 | 17,6 | 14,0 | 11,0 | 10,3 | 12,8 | 15,3 | 18,2 | 20,8 | 22,9 |
| Mendoza Aero | 25,9 | 24,2 | 21,7 | 16,9 | 12,5 | 9,1 | 8,4 | 11,3 | 14,7 | 18,8 | 22,3 | 25,0 |
| Buenos Aires Aeroparque | 24,5 | 23,7 | 22,1 | 18,5 | 15,3 | 12,3 | 11,3 | 12,9 | 14,7 | 17,6 | 20,6 | 23,2 |
| Neuquén Aero | 24,1 | 22,6 | 19,5 | 14,2 | 9,9 | 7,1 | 6,4 | 8,8 | 12,0 | 15,7 | 19,5 | 22,4 |
| Ushuaia Aero | 9,6 | 9,5 | 8,4 | 6,2 | 4,2 | 2,1 | 2,0 | 2,9 | 4,4 | 6,2 | 7,6 | 8,7 |

### Máximos y mínimos históricos por estación

| Estación | Récord de calor | Fecha | Récord de frío | Fecha | Días con helada |
|:--|--:|:--|--:|:--|--:|
| Mendoza Aero | 44,4 °C | 30/01/2003 | -7,8 °C | 10/07/1976 | 6,4 % |
| Córdoba Aero | 42,4 °C | 22/12/2011 | -8,3 °C | 17/07/2017 | 4,5 % |
| Neuquén Aero | 42,3 °C | 21/01/1980 | -12,8 °C | 13/06/1961 | 15,1 % |
| Salta Aero | 39,9 °C | 28/11/1972 | -9,4 °C | 05/08/1966 | 5,8 % |
| Buenos Aires Aeroparque | 37,8 °C | 27/12/2013 | -2,0 °C | 16/07/1977 | 0,0 % |
| Ushuaia Aero | 27,5 °C | 09/02/2004 | -13,9 °C | 18/06/1958 | 21,3 % |

Son los extremos **dentro de los datos disponibles** en GHCN-Daily. Como desde 2000 faltan muchas `TMAX`
(sobre todo en Aeroparque, con 38 % de días válidos), algunos récords recientes pueden no estar en la serie.

### Hallazgos principales

1. **Las olas de calor se duplicaron en la década de 2010.** Contando olas de al menos 3 días seguidos con
   temperatura media sobre el percentil 90 de cada estación, en cinco de las seis ciudades la década 2010-2019
   tuvo entre 1,1 y 1,8 olas por verano, contra 0,2 a 1,0 en 1980-2009. Mendoza pasó de 6-7 olas por década
   a 18, con la más larga de 9 días; Salta, de 2 a 12. La excepción es Ushuaia.

   | Olas por verano | 1980s | 1990s | 2000s | 2010s |
   |:--|--:|--:|--:|--:|
   | Salta Aero | 0,20 | 0,31 | 0,70 | 1,50 |
   | Córdoba Aero | 0,80 | 0,50 | 0,80 | 1,10 |
   | Mendoza Aero | 0,70 | 0,60 | 0,60 | 1,80 |
   | Buenos Aires Aeroparque | 1,03 | 0,63 | 0,50 | 1,10 |
   | Neuquén Aero | 0,53 | 0,51 | 0,80 | 1,30 |
   | Ushuaia Aero | 1,38 | 0,38 | 0,90 | 0,50 |

2. **Calentamiento moderado y desigual.** La temperatura media de 2010-2019 respecto de la primera década con
   datos completos fue +0,57 °C en Mendoza, +0,49 °C en Salta y en Aeroparque (contra los 90), +0,35 °C en
   Neuquén y +0,18 °C en Ushuaia. Córdoba no muestra cambio (-0,06 °C).
3. **Los nulos de `TMAX` no son aleatorios.** Desde 2010 falta la máxima en alrededor de la mitad de los días.
   En Ushuaia, Aeroparque y Córdoba los días sin `TMAX` tienen una temperatura media entre 0,8 y 1,5 °C más alta
   que los días con dato. Por eso las tendencias y las olas de calor se calculan con `TAVG` y no se imputan nulos.
4. **Amplitud climática:** Mendoza tiene el verano más caluroso (25,9 °C de media en enero) y Neuquén el mayor
   rango absoluto (55,1 °C entre su récord de calor y el de frío). En Ushuaia hiela uno de cada cinco días.

## Decisiones técnicas

- **DuckDB embebido y en memoria:** no hay servidor ni archivo de base de datos. Los datos persisten como
  archivos abiertos (CSV y Parquet) que cualquier herramienta puede leer; DuckDB es sólo el motor que los
  consulta. El `.gitignore` excluye `*.duckdb` por las dudas.
- **SQL en archivos separados:** cada consulta es un `.sql` legible y versionable; el Python sólo orquesta.
- **CSV → Parquet una vez:** limpiar en cada consulta cuesta 255 ms; leer el Parquet limpio, 16 ms.
- **Los CSV originales no se suben:** `data/raw/` está en `.gitignore` y `main.py` los descarga de NOAA. Sí se
  sube el Parquet limpio (0,7 MB) y los resultados, para poder revisarlos sin ejecutar nada.
- **Datos consultados en diciembre de 2026.** Los archivos de NOAA llegaban hasta el 24/08/2025 al momento de
  la descarga; si NOAA los actualiza, una nueva corrida puede dar números algo distintos.

## Autor

Tomás Enrique Rotllant ([@Tomasenr1](https://github.com/Tomasenr1)), Data Science II, Coderhouse.
