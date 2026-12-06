"""Configuración centralizada: rutas, estaciones, fuente de datos y reglas de limpieza."""

from __future__ import annotations

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
SQL_DIR = BASE_DIR / "sql"
RESULTS_DIR = BASE_DIR / "results"

OUTPUT_PARQUET = PROCESSED_DIR / "clima_diario.parquet"
OUTPUT_TIMINGS = RESULTS_DIR / "tiempos.json"
OUTPUT_SUMMARY = RESULTS_DIR / "resultados.md"

# --- Fuente: NOAA GHCN-Daily (Global Historical Climatology Network, versión diaria) ---
# Un CSV por estación, con encabezado, servido por NCEI. Las temperaturas vienen en décimas de °C.
NOAA_URL = "https://www.ncei.noaa.gov/data/global-historical-climatology-network-daily/access/{station}.csv"

# Seis estaciones argentinas, una por región climática, con TAVG (temperatura media) completa desde los 80.
# En Buenos Aires se usa Aeroparque y no el Observatorio: la serie del Observatorio es más larga pero
# le falta TAVG entre 1980 y 2010, justo el período que se compara.
STATIONS: dict[str, str] = {
    "AR000870470": "Salta Aero",
    "AR000087344": "Córdoba Aero",
    "AR000087418": "Mendoza Aero",
    "ARM00087582": "Buenos Aires Aeroparque",
    "AR000087715": "Neuquén Aero",
    "ARM00087938": "Ushuaia Aero",
}

HTTP_TIMEOUT = 60  # segundos por descarga

# --- Reglas de limpieza y análisis (se pasan a DuckDB con SET VARIABLE) ---
SQL_VARIABLES: dict[str, int | float] = {
    # Rango físicamente plausible para Argentina (°C). Fuera de él, el dato se descarta.
    "temp_min_plausible": -40.0,
    "temp_max_plausible": 50.0,
    # Un mes entra en los promedios sólo si tiene al menos esta cantidad de días válidos.
    "min_dias_mes": 20,
    # Un año entra en la tendencia sólo si sus 12 meses pasan el filtro anterior.
    "min_meses_anio": 12,
    # Período de referencia climatológica (normal 1991-2020 de la OMM).
    "normal_desde": 1991,
    "normal_hasta": 2020,
    # Décadas que se comparan en tendencia y olas de calor: 1980-1989 a 2010-2019, el período en el que
    # TAVG está completa. Una década cuenta si tiene al menos min_anios_decada años válidos.
    "decada_desde": 1980,
    "decada_hasta": 2019,
    "min_anios_decada": 5,
    # Ola de calor: al menos N días seguidos con TAVG sobre el percentil P de la estación (verano).
    "ola_percentil": 0.90,
    "ola_min_dias": 3,
}

# Consultas analíticas, en orden de ejecución (archivo .sql -> nombre del resultado).
ANALYSIS_QUERIES: list[tuple[str, str]] = [
    ("01_calidad_datos.sql", "calidad_datos"),
    ("02_promedios_mensuales.sql", "promedios_mensuales"),
    ("03_extremos_historicos.sql", "extremos_historicos"),
    ("04_tendencia_decadas.sql", "tendencia_decadas"),
    ("05_olas_de_calor.sql", "olas_de_calor"),
    ("06_nulos_no_aleatorios.sql", "nulos_no_aleatorios"),
]

BENCHMARK_RUNS = 5  # repeticiones para medir CSV vs Parquet (se informa la mediana)
