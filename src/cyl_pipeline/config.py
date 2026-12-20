"""Rutas y constantes. Todo se puede cambiar con variables de entorno."""

import csv
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# Bronce vive en el repositorio (pesa poco y así GitHub Actions lo conserva entre días).
DATA_DIR = Path(os.getenv("CYL_DATA_DIR", ROOT / "data"))
BRONZE_DIR = DATA_DIR / "bronze"

# La base DuckDB se regenera; en local run.ps1 la manda a D:.
DUCKDB_PATH = Path(os.getenv("CYL_DUCKDB_PATH", ROOT / "warehouse" / "cyl.duckdb"))

DBT_DIR = ROOT / "transform"

JCYL_API = "https://analisis.datosabiertos.jcyl.es/api/explore/v2.1/catalog/datasets"
OPEN_METEO_ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"

# Datasets de la Junta (portal de datos abiertos de Castilla y León)
DS_AIRE_HISTORICO = "calidad-del-aire-datos-historicos-diarios"  # 1997-2025, diario
DS_AIRE_DIARIO = "datos-diarios-de-calidad-del-aire"  # año en curso, diario
DS_AIRE_HOY = "calidad-del-aire-del-dia-en-curso"  # hoy, horario
DS_ESTACIONES = "estaciones-de-control-de-la-calidad-del-aire"

CLIMA_DESDE = "1997-01-01"


def ciudades() -> list[dict]:
    """Ciudades con coordenadas, leídas del seed de dbt para no duplicar la lista."""
    with open(DBT_DIR / "seeds" / "ciudades.csv", encoding="utf-8") as f:
        return list(csv.DictReader(f))
