"""Salida de resultados: un CSV por consulta, tiempos en JSON y un resumen en Markdown."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src import config

MESES = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]


def save_csv(df: pd.DataFrame, name: str, results_dir: Path | None = None) -> Path:
    results_dir = results_dir or config.RESULTS_DIR
    results_dir.mkdir(parents=True, exist_ok=True)
    path = results_dir / f"{name}.csv"
    df.to_csv(path, index=False, encoding="utf-8")
    return path


def save_timings(timings: dict, path: Path | None = None) -> Path:
    path = path or config.OUTPUT_TIMINGS
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(timings, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def monthly_pivot(df: pd.DataFrame, column: str = "tavg_media") -> pd.DataFrame:
    """Promedios mensuales en formato ancho (estación x mes) para leerlos como tabla."""
    order = list(dict.fromkeys(df["estacion"]))
    pivot = df.pivot(index="estacion", columns="mes", values=column).reindex(order)
    pivot.columns = [MESES[m - 1] for m in pivot.columns]
    return pivot.reset_index()


def _md(df: pd.DataFrame) -> str:
    return df.to_markdown(index=False, floatfmt=".2f")


def write_summary(results: dict[str, pd.DataFrame], timings: dict, path: Path | None = None) -> Path:
    path = path or config.OUTPUT_SUMMARY
    trend = results["tendencia_decadas"]
    last = trend.groupby("estacion", sort=False).tail(1)[
        ["estacion", "primera_decada", "decada", "tavg", "cambio_vs_primera_decada"]
    ].rename(columns={"decada": "ultima_decada"})
    waves = results["olas_de_calor"]
    waves_wide = waves.pivot(index="estacion", columns="decada", values="olas_por_verano").reindex(
        list(dict.fromkeys(waves["estacion"]))
    ).reset_index()

    parts = [
        "# Resultados del análisis",
        "",
        "Generado por `python main.py`. Cada tabla está completa en el CSV del mismo nombre.",
        "",
        "## Tiempos de respuesta (ms)",
        "",
        _md(pd.DataFrame([{"consulta": k, "ms": v} for k, v in timings["consultas_ms"].items()])),
        "",
        f"Promedios mensuales: {timings['benchmark_ms']['csv_crudo']} ms leyendo los CSV crudos contra "
        f"{timings['benchmark_ms']['parquet']} ms leyendo el Parquet (mediana de {config.BENCHMARK_RUNS} corridas).",
        "",
        "## 1. Calidad de datos",
        "",
        _md(results["calidad_datos"]),
        "",
        "## 2. Temperatura media mensual (TAVG), normal 1991-2020 (°C)",
        "",
        _md(monthly_pivot(results["promedios_mensuales"])),
        "",
        "## 3. Extremos históricos",
        "",
        _md(results["extremos_historicos"]),
        "",
        "## 4. Temperatura media (TAVG) por década: última década vs. la primera",
        "",
        _md(last),
        "",
        "## 5. Olas de calor por verano, por década",
        "",
        waves_wide.to_markdown(index=False, floatfmt=".2f"),
        "",
        "## 6. Nulos no aleatorios: TAVG de los días con y sin TMAX",
        "",
        _md(results["nulos_no_aleatorios"]),
        "",
    ]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(parts), encoding="utf-8")
    return path
