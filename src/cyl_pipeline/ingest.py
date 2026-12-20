"""Ingesta a bronce: Junta de Castilla y León (aire) y Open-Meteo (clima)."""

from datetime import date, timedelta

import duckdb

from . import bronze, config

B = config.BRONZE_DIR


def _log(msg: str) -> None:
    print(f"[bronce] {msg}", flush=True)


# --- Calidad del aire (Junta) -------------------------------------------------

def aire_historico(con) -> None:
    """Histórico diario 1997-2025. Solo hace falta una vez (o si la Junta lo actualiza)."""
    f = bronze.jcyl_export(config.DS_AIRE_HISTORICO)
    try:
        n = bronze.overwrite(
            con, f"SELECT * EXCLUDE (posicion) FROM read_parquet('{f.as_posix()}')",
            B / "aire_historico_diario" / "aire_historico_diario.parquet", config.DS_AIRE_HISTORICO,
        )
    finally:
        f.unlink(missing_ok=True)
    _log(f"aire_historico_diario: {n} filas")


def aire_diario(con) -> None:
    """Datos diarios del año en curso (la Junta lo publica con retraso)."""
    f = bronze.jcyl_export(config.DS_AIRE_DIARIO)
    try:
        n = bronze.overwrite(
            con, f"SELECT * EXCLUDE (posicion) FROM read_parquet('{f.as_posix()}')",
            B / "aire_diario" / "aire_diario.parquet", config.DS_AIRE_DIARIO,
        )
    finally:
        f.unlink(missing_ok=True)
    _log(f"aire_diario: {n} filas")


def aire_hoy(con) -> None:
    """Datos horarios del día en curso. Se guarda un fichero por día y se va completando."""
    f = bronze.jcyl_export(config.DS_AIRE_HOY)
    try:
        src = f"read_parquet('{f.as_posix()}')"
        dias = [r[0] for r in con.execute(f"SELECT DISTINCT CAST(dia AS VARCHAR) FROM {src}").fetchall()]
        for dia in dias:
            n = bronze.upsert(
                con, f"SELECT * FROM {src} WHERE CAST(dia AS VARCHAR) = '{dia}'",
                B / "aire_horario" / f"dia={dia}.parquet",
                keys=["dia", "hora", "idestacion", "contaminantes"], source=config.DS_AIRE_HOY,
            )
            _log(f"aire_horario dia={dia}: {n} filas acumuladas")
    finally:
        f.unlink(missing_ok=True)


def estaciones(con) -> None:
    f = bronze.jcyl_export(config.DS_ESTACIONES)
    try:
        n = bronze.overwrite(
            con, f"SELECT * EXCLUDE (posicion) FROM read_parquet('{f.as_posix()}')",
            B / "estaciones" / "estaciones.parquet", config.DS_ESTACIONES,
        )
    finally:
        f.unlink(missing_ok=True)
    _log(f"estaciones: {n} filas")


# --- Clima (Open-Meteo, reanálisis ERA5, gratis y sin clave) ------------------

DAILY_VARS = "temperature_2m_max,temperature_2m_min,temperature_2m_mean,precipitation_sum"


def clima(con, desde: date, hasta: date) -> None:
    """Clima diario por ciudad. Se guarda un fichero por mes y se actualiza por clave."""
    for c in config.ciudades():
        f = bronze.download(
            config.OPEN_METEO_ARCHIVE,
            params={
                "latitude": c["lat"], "longitude": c["lon"],
                "start_date": desde.isoformat(), "end_date": hasta.isoformat(),
                "daily": DAILY_VARS, "timezone": "Europe/Madrid",
            },
            suffix=".json",
        )
        try:
            # La respuesta trae arrays paralelos; los convertimos en filas.
            ciudad = c["ciudad"].replace("'", "''")
            rows = f"""
                SELECT '{ciudad}' AS ciudad,
                       latitude, longitude, elevation,
                       unnest(daily.time) AS fecha,
                       unnest(daily.temperature_2m_max) AS temperature_2m_max,
                       unnest(daily.temperature_2m_min) AS temperature_2m_min,
                       unnest(daily.temperature_2m_mean) AS temperature_2m_mean,
                       unnest(daily.precipitation_sum) AS precipitation_sum
                FROM read_json('{f.as_posix()}')
            """
            con.execute(f"CREATE OR REPLACE TEMP TABLE clima_tmp AS {rows}")
            meses = [r[0] for r in con.execute(
                "SELECT DISTINCT strftime(CAST(fecha AS DATE), '%Y-%m') FROM clima_tmp ORDER BY 1").fetchall()]
            for mes in meses:
                bronze.upsert(
                    con, f"SELECT * FROM clima_tmp WHERE strftime(CAST(fecha AS DATE), '%Y-%m') = '{mes}'",
                    B / "clima_diario" / f"mes={mes}.parquet",
                    keys=["ciudad", "fecha"], source="open-meteo-archive",
                )
        finally:
            f.unlink(missing_ok=True)
        _log(f"clima {c['ciudad']}: {desde} -> {hasta}")


# --- Orquestación --------------------------------------------------------------

def run_backfill() -> None:
    with duckdb.connect() as con:
        estaciones(con)
        aire_historico(con)
        aire_diario(con)
        aire_hoy(con)
        clima(con, date.fromisoformat(config.CLIMA_DESDE), date.today() - timedelta(days=1))


def run_daily() -> None:
    with duckdb.connect() as con:
        aire_hoy(con)
        aire_diario(con)
        estaciones(con)
        # Releemos 10 días: el reanálisis corrige los últimos días y así se cubren fallos.
        clima(con, date.today() - timedelta(days=10), date.today() - timedelta(days=1))
