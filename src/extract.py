"""Obtención de datos: descarga los CSV de NOAA GHCN-Daily o devuelve sus URLs.

DuckDB puede leer los CSV directamente desde la URL (extensión httpfs). Por defecto igual se guardan
una vez en data/raw/ para que las corridas siguientes no dependan de internet y midan el motor, no la red.
"""

from __future__ import annotations

import logging
from pathlib import Path

import requests

from src import config

logger = logging.getLogger(__name__)


def station_url(station_id: str) -> str:
    return config.NOAA_URL.format(station=station_id)


def station_urls(stations: dict[str, str] | None = None) -> list[str]:
    """URLs de los CSV, para que DuckDB los consulte sin descargarlos (modo --remote)."""
    return [station_url(s) for s in (stations or config.STATIONS)]


def download_stations(
    stations: dict[str, str] | None = None, raw_dir: Path | None = None, force: bool = False
) -> list[Path]:
    """Descarga un CSV por estación en data/raw/. Reutiliza los que ya existen salvo con force=True."""
    stations = stations or config.STATIONS
    raw_dir = raw_dir or config.RAW_DIR
    raw_dir.mkdir(parents=True, exist_ok=True)

    paths: list[Path] = []
    for station_id, name in stations.items():
        path = raw_dir / f"{station_id}.csv"
        if path.exists() and not force:
            logger.info("Ya descargado: %s (%s)", path.name, name)
        else:
            url = station_url(station_id)
            try:
                response = requests.get(url, timeout=config.HTTP_TIMEOUT)
                response.raise_for_status()
            except requests.RequestException as exc:
                raise RuntimeError(f"No se pudo descargar {name} desde {url}: {exc}") from exc
            tmp = path.with_suffix(".part")
            tmp.write_bytes(response.content)
            tmp.replace(path)  # escritura atómica: nunca queda un CSV a medias
            logger.info("Descargado: %s (%s, %.1f MB)", path.name, name, path.stat().st_size / 1e6)
        paths.append(path)
    return paths
