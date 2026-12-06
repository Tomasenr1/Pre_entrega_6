"""Análisis de datos meteorológicos con DuckDB sobre archivos CSV y Parquet.

Uso:
    python main.py            # descarga los CSV de NOAA a data/raw (sólo la primera vez) y analiza
    python main.py --force    # vuelve a descargar los CSV
    python main.py --remote   # no descarga: DuckDB lee los CSV directamente desde la URL de NOAA

Códigos de salida:
    0 = OK | 1 = falló la descarga | 2 = falló una consulta
"""

from __future__ import annotations

import argparse
import logging
import sys
import time

import duckdb

from src import config, database, report
from src.extract import download_stations, station_urls

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)-7s | %(message)s", datefmt="%H:%M:%S")
logger = logging.getLogger("clima")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Análisis de clima (NOAA GHCN-Daily) con DuckDB")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--force", action="store_true", help="volver a descargar los CSV aunque ya existan")
    group.add_argument("--remote", action="store_true", help="consultar los CSV desde la URL, sin descargarlos")
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    # --- 1. Datos: archivos locales o URLs ---
    if args.remote:
        sources = station_urls()
        logger.info("Modo remoto: DuckDB lee %d CSV desde ncei.noaa.gov", len(sources))
    else:
        try:
            sources = download_stations(force=args.force)
        except RuntimeError as exc:
            logger.error("%s", exc)
            return 1

    con = database.connect()
    try:
        # --- 2. Tabla virtual sobre los CSV + limpieza -> Parquet ---
        database.register_stations(con)
        database.register_raw_view(con, sources)
        start = time.perf_counter()
        raw_rows = con.execute("SELECT count(*) FROM clima_raw").fetchone()[0]
        parquet = database.clean_to_parquet(con)
        clean_ms = (time.perf_counter() - start) * 1000
        database.register_clean_view(con, parquet)
        logger.info("CSV -> Parquet: %d filas limpias en %.0f ms (%s, %.2f MB)",
                    raw_rows, clean_ms, parquet.relative_to(config.BASE_DIR), parquet.stat().st_size / 1e6)

        # --- 3. Consultas analíticas sobre el Parquet ---
        results, timings = {}, {"limpieza_csv_a_parquet_ms": round(clean_ms, 1), "consultas_ms": {}}
        for filename, name in config.ANALYSIS_QUERIES:
            df, ms = database.timed_query(con, filename)
            results[name] = df
            timings["consultas_ms"][name] = round(ms, 1)
            report.save_csv(df, name)
            logger.info("%-22s %4d filas en %6.1f ms", name, len(df), ms)

        # --- 4. Benchmark CSV vs Parquet y resumen ---
        timings["benchmark_ms"] = database.benchmark_csv_vs_parquet(con)
        logger.info("Promedios mensuales: CSV crudo %.1f ms | Parquet %.1f ms",
                    timings["benchmark_ms"]["csv_crudo"], timings["benchmark_ms"]["parquet"])
    except duckdb.Error as exc:
        logger.error("Falló una consulta de DuckDB: %s", exc)
        return 2
    finally:
        con.close()

    report.save_timings(timings)
    summary = report.write_summary(results, timings)
    logger.info("Resultados: %s y los CSV de %s", summary.relative_to(config.BASE_DIR),
                config.RESULTS_DIR.relative_to(config.BASE_DIR))
    return 0


if __name__ == "__main__":
    sys.exit(main())
