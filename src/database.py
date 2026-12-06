"""Motor analítico: DuckDB embebido y en memoria, consultando los archivos directamente.

No se crea ningún archivo .duckdb: la conexión vive en memoria y las "tablas" son vistas (tablas
virtuales) sobre los CSV o el Parquet. Lo único que se persiste son los archivos de datos.
"""

from __future__ import annotations

import logging
import statistics
import time
from pathlib import Path

import duckdb
import pandas as pd

from src import config

logger = logging.getLogger(__name__)


def _literal(path: Path) -> str:
    """Ruta como literal SQL (las rutas de Windows pueden tener espacios o comillas)."""
    return "'" + path.as_posix().replace("'", "''") + "'"


def connect(variables: dict | None = None) -> duckdb.DuckDBPyConnection:
    """Conexión en memoria con las reglas de limpieza cargadas como variables SQL."""
    con = duckdb.connect(database=":memory:")
    for name, value in (variables or config.SQL_VARIABLES).items():
        con.execute(f"SET VARIABLE {name} = ?", [value])
    return con


def register_stations(con: duckdb.DuckDBPyConnection, stations: dict[str, str] | None = None) -> None:
    """Tabla chica con el nombre legible de cada estación y el orden (norte a sur) para los reportes."""
    rows = [(sid, name, i) for i, (sid, name) in enumerate((stations or config.STATIONS).items())]
    con.execute("CREATE OR REPLACE TABLE estaciones (estacion_id VARCHAR, nombre VARCHAR, orden INTEGER)")
    con.executemany("INSERT INTO estaciones VALUES (?, ?, ?)", rows)


def register_raw_view(con: duckdb.DuckDBPyConnection, sources: list[str | Path]) -> None:
    """Registra los CSV (rutas locales o URLs) como la tabla virtual clima_raw, sin cargarlos.

    union_by_name: no todas las estaciones traen las mismas columnas (por ejemplo SNWD), así que se
    alinean por nombre. all_varchar: la vista expone el dato crudo tal cual; el tipado se hace en la limpieza.
    """
    if any(str(s).startswith("http") for s in sources):
        con.execute("INSTALL httpfs; LOAD httpfs;")
    paths = [Path(s).as_posix() if not str(s).startswith("http") else str(s) for s in sources]
    # Una vista no admite parámetros preparados: la lista de archivos va como literal SQL escapado.
    files = ", ".join("'" + p.replace("'", "''") + "'" for p in paths)
    con.execute(
        "CREATE OR REPLACE VIEW clima_raw AS "
        f"SELECT * FROM read_csv([{files}], header = true, union_by_name = true, all_varchar = true)"
    )


def run_sql_file(con: duckdb.DuckDBPyConnection, filename: str) -> None:
    con.execute((config.SQL_DIR / filename).read_text(encoding="utf-8"))


def clean_to_parquet(con: duckdb.DuckDBPyConnection, output: Path | None = None) -> Path:
    """Aplica sql/00_limpieza.sql y guarda el resultado en Parquet con COPY (sin pasar por Pandas)."""
    output = output or config.OUTPUT_PARQUET
    output.parent.mkdir(parents=True, exist_ok=True)
    run_sql_file(con, "00_limpieza.sql")
    tmp = output.with_suffix(".tmp.parquet")
    con.execute(
        f"COPY (SELECT * FROM clima_limpio ORDER BY estacion_id, fecha) "
        f"TO {_literal(tmp)} (FORMAT parquet, COMPRESSION zstd)"
    )
    tmp.replace(output)
    return output


def register_clean_view(con: duckdb.DuckDBPyConnection, parquet: Path | None = None) -> None:
    """Tabla virtual clima sobre el Parquet limpio: es la que usan todas las consultas analíticas."""
    parquet = parquet or config.OUTPUT_PARQUET
    con.execute(f"CREATE OR REPLACE VIEW clima AS SELECT * FROM read_parquet({_literal(parquet)})")


def timed_query(con: duckdb.DuckDBPyConnection, filename: str) -> tuple[pd.DataFrame, float]:
    """Ejecuta un .sql y devuelve el resultado y el tiempo en milisegundos."""
    sql = (config.SQL_DIR / filename).read_text(encoding="utf-8")
    start = time.perf_counter()
    df = con.execute(sql).df()
    elapsed = (time.perf_counter() - start) * 1000
    for col in df.select_dtypes(include="datetime").columns:  # DATE de DuckDB llega como datetime64
        df[col] = df[col].dt.date
    return df, elapsed


def benchmark_csv_vs_parquet(con: duckdb.DuckDBPyConnection, runs: int | None = None) -> dict[str, float]:
    """Mide la misma consulta (promedios mensuales) leyendo los CSV crudos y leyendo el Parquet.

    Sobre los CSV, la vista clima pasa a ser clima_limpio: cada corrida vuelve a parsear el texto
    y a limpiar. Sobre el Parquet, lee columnas ya tipadas y limpias. Se informa la mediana.
    """
    runs = runs or config.BENCHMARK_RUNS
    results: dict[str, float] = {}
    for label, source in (("csv_crudo", "clima_limpio"), ("parquet", None)):
        if source:
            con.execute(f"CREATE OR REPLACE VIEW clima AS SELECT * FROM {source}")
        else:
            register_clean_view(con)
        times = [timed_query(con, "02_promedios_mensuales.sql")[1] for _ in range(runs)]
        results[label] = round(statistics.median(times), 1)
    register_clean_view(con)  # deja la vista apuntando al Parquet
    return results
