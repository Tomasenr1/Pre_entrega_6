"""Tests offline: CSV sintéticos con el mismo formato que NOAA GHCN-Daily (no usan internet)."""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pytest

from src import database

HEADER = ('"STATION","DATE","LATITUDE","LONGITUDE","ELEVATION","NAME","PRCP","PRCP_ATTRIBUTES",'
          '"TMAX","TMAX_ATTRIBUTES","TMIN","TMIN_ATTRIBUTES","TAVG","TAVG_ATTRIBUTES"')
STATIONS = {"TEST0000001": "Estación A", "TEST0000002": "Estación B"}


def row(station: str, date: str, tmax: str = "", tmin: str = "", tavg: str = "",
        tmax_attr: str = ",,S", tmin_attr: str = ",,S", tavg_attr: str = "H,,S") -> str:
    """Una línea como las de NOAA: valores en décimas de °C, con espacios y comillas."""
    def q(value: str) -> str:
        return f'"{value}"' if value else ""
    return (f'"{station}","{date}","-31.3","-64.2","489.0","TEST, AR","0",",,S",'
            f'{q(tmax)},{q(tmax_attr if tmax else "")},{q(tmin)},{q(tmin_attr if tmin else "")},'
            f'{q(tavg)},{q(tavg_attr if tavg else "")}')


def write_csv(path: Path, lines: list[str], header: str = HEADER) -> Path:
    path.write_text("\n".join([header, *lines]) + "\n", encoding="utf-8")
    return path


@pytest.fixture
def con():
    connection = database.connect()
    database.register_stations(connection, STATIONS)
    yield connection
    connection.close()


def load(con, tmp_path: Path, sources: list[Path]):
    database.register_raw_view(con, sources)
    parquet = database.clean_to_parquet(con, tmp_path / "out" / "clima.parquet")
    database.register_clean_view(con, parquet)
    return con.execute("SELECT * FROM clima ORDER BY estacion_id, fecha").df()


def test_convierte_decimas_a_grados(con, tmp_path):
    csv = write_csv(tmp_path / "a.csv", [row("TEST0000001", "2020-01-01", "  305", "  181", "  240")])
    df = load(con, tmp_path, [csv])
    assert df.loc[0, ["tmax", "tmin", "tavg"]].tolist() == [30.5, 18.1, 24.0]
    assert df.loc[0, "tmedia_minmax"] == pytest.approx(24.3)


def test_celda_vacia_queda_nula_y_no_se_imputa(con, tmp_path):
    csv = write_csv(tmp_path / "a.csv", [row("TEST0000001", "2020-01-01", tmin="150", tavg="200")])
    df = load(con, tmp_path, [csv])
    assert df.loc[0, "tmax"] != df.loc[0, "tmax"]  # NaN
    assert bool(df.loc[0, "tmax_vacio"])
    assert df.loc[0, "tmin"] == 15.0


def test_flag_de_calidad_descarta_el_dato(con, tmp_path):
    csv = write_csv(tmp_path / "a.csv", [row("TEST0000001", "2020-01-01", "300", "150", "220", tmax_attr=",I,S")])
    df = load(con, tmp_path, [csv])
    assert df["tmax"].isna().all()
    assert bool(df.loc[0, "descartado_calidad"])
    assert df.loc[0, "tmin"] == 15.0  # el resto del día se conserva


def test_valor_fuera_de_rango_se_descarta(con, tmp_path):
    csv = write_csv(tmp_path / "a.csv", [row("TEST0000001", "2020-01-01", "999", "150", "200")])
    df = load(con, tmp_path, [csv])
    assert df["tmax"].isna().all()
    assert bool(df.loc[0, "descartado_calidad"])


def test_tmax_menor_que_tmin_anula_ambas(con, tmp_path):
    csv = write_csv(tmp_path / "a.csv", [row("TEST0000001", "2020-01-01", "100", "200", "150")])
    df = load(con, tmp_path, [csv])
    assert df[["tmax", "tmin", "tmedia_minmax"]].isna().all().all()
    assert bool(df.loc[0, "descartado_inconsistente"])
    assert df.loc[0, "tavg"] == 15.0  # TAVG es otra medición y se conserva


def test_fecha_repetida_deja_una_sola_fila(con, tmp_path):
    line = row("TEST0000001", "2020-01-01", "300", "150", "220")
    df = load(con, tmp_path, [write_csv(tmp_path / "a.csv", [line, line])])
    assert len(df) == 1


def test_une_archivos_con_columnas_distintas(con, tmp_path):
    """union_by_name: una estación trae SNWD y la otra no."""
    a = write_csv(tmp_path / "a.csv", [row("TEST0000001", "2020-01-01", "300", "150", "220")])
    header_b = HEADER + ',"SNWD","SNWD_ATTRIBUTES"'
    b = write_csv(tmp_path / "b.csv", [row("TEST0000002", "2020-01-01", "100", "-20", "40") + ',"0",",,S"'],
                  header=header_b)
    df = load(con, tmp_path, [a, b])
    assert sorted(df["estacion_id"]) == ["TEST0000001", "TEST0000002"]
    assert df.loc[df["estacion_id"] == "TEST0000002", "tmin"].item() == -2.0


def test_mes_con_pocos_dias_no_entra_en_el_promedio(con, tmp_path):
    lines = [row("TEST0000001", f"2000-01-{d:02d}", tavg="200") for d in range(1, 26)]   # 25 días: entra
    lines += [row("TEST0000001", f"2000-02-{d:02d}", tavg="250") for d in range(1, 11)]  # 10 días: no entra
    load(con, tmp_path, [write_csv(tmp_path / "a.csv", lines)])
    df, _ = database.timed_query(con, "02_promedios_mensuales.sql")
    por_mes = df.set_index("mes")
    assert por_mes.loc[1, "tavg_media"] == 20.0
    assert por_mes.loc[2, "tavg_media"] != por_mes.loc[2, "tavg_media"]  # NaN
    assert por_mes.loc[2, "anios_tavg"] == 0


def test_ola_de_calor_exige_dias_seguidos(con, tmp_path):
    # Enero 2000 con 25 °C y dos rachas calurosas (40 °C): una de 4 días seguidos y otra de 2.
    hot = {5, 6, 7, 8, 20, 21}
    lines = [row("TEST0000001", f"2000-01-{d:02d}", tavg="400" if d in hot else "250") for d in range(1, 32)]
    # El umbral (percentil 90) se calcula sobre los veranos 1991-2020: se agrega un enero de referencia.
    lines += [row("TEST0000001", f"1995-01-{d:02d}", tavg="250" if d < 28 else "300") for d in range(1, 32)]
    load(con, tmp_path, [write_csv(tmp_path / "a.csv", lines)])
    con.execute("SET VARIABLE min_anios_decada = 0")
    df, _ = database.timed_query(con, "05_olas_de_calor.sql")
    decada_2000 = df[df["decada"] == "2000s"].iloc[0]
    assert decada_2000["olas"] == 1          # la racha de 2 días no cuenta
    assert decada_2000["ola_mas_larga_dias"] == 4


def test_extremo_historico_devuelve_su_fecha(con, tmp_path):
    lines = [row("TEST0000001", "2001-01-01", "350", "200", "270"),
             row("TEST0000001", "2002-01-15", "412", "220", "300"),
             row("TEST0000001", "2003-07-10", "100", "-55", "20")]
    load(con, tmp_path, [write_csv(tmp_path / "a.csv", lines)])
    df, ms = database.timed_query(con, "03_extremos_historicos.sql")
    r = df.iloc[0]
    assert (r["tmax_record"], r["fecha_tmax_record"]) == (41.2, dt.date(2002, 1, 15))
    assert (r["tmin_record"], r["fecha_tmin_record"]) == (-5.5, dt.date(2003, 7, 10))
    assert ms >= 0


def test_no_se_crea_ningun_archivo_duckdb(con, tmp_path):
    csv = write_csv(tmp_path / "a.csv", [row("TEST0000001", "2020-01-01", "300", "150", "220")])
    load(con, tmp_path, [csv])
    assert not list(tmp_path.rglob("*.duckdb")) and not list(tmp_path.rglob("*.wal"))
