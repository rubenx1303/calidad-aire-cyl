"""Acceso a la base DuckDB desde el panel.

Cada consulta abre y cierra la base en solo lectura: así el botón «Ejecutar»
puede escribir en ella sin bloqueos.
"""

import os
import sys
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from cyl_pipeline import config  # noqa: E402

DB = config.DUCKDB_PATH
DBT_DIR = config.DBT_DIR
DBT_TARGET = Path(os.getenv("DBT_TARGET_PATH", config.DBT_DIR / "target"))


@st.cache_data(show_spinner=False)
def sql(query: str, params: tuple = ()) -> pd.DataFrame:
    with duckdb.connect(str(DB), read_only=True) as con:
        return con.execute(query, list(params)).df()


def hay_base() -> bool:
    return DB.exists()


def ciudades() -> list[str]:
    return sql("select ciudad from ref.ciudades order by ciudad")["ciudad"].tolist()
