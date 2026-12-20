# Ejecuta el pipeline en local dejando lo pesado fuera de OneDrive.
#   .\run.ps1 backfill   -> descarga el histórico (una sola vez)
#   .\run.ps1 daily      -> descarga lo de hoy y transforma (lo que hace GitHub Actions)
#   .\run.ps1 transform  -> solo dbt (plata y oro + tests)
#   .\run.ps1 panel      -> abre el panel con menú en el navegador
#
# Entorno de Python, base DuckDB y temporales de dbt van a $LocalDir (disco interno, rápido).
# La caché de descargas de uv va al disco externo para ahorrar espacio en C:, si está conectado.

$LocalDir = 'C:\dev\calidad-aire-cyl'
$UvCache  = 'D:\dev\uv-cache'
if (-not (Test-Path 'D:\')) { $UvCache = 'C:\dev\uv-cache' }
New-Item -ItemType Directory -Force $LocalDir, $UvCache | Out-Null

$env:UV_PROJECT_ENVIRONMENT = Join-Path $LocalDir '.venv'
$env:UV_CACHE_DIR           = $UvCache
$env:UV_LINK_MODE           = 'copy'   # caché y entorno en discos distintos
$env:CYL_DUCKDB_PATH        = Join-Path $LocalDir 'cyl.duckdb'
$env:DBT_TARGET_PATH        = Join-Path $LocalDir 'dbt-target'
$env:DBT_LOG_PATH           = Join-Path $LocalDir 'dbt-logs'
$env:PYTHONUTF8             = '1'

Push-Location $PSScriptRoot
try {
    # Siempre con el grupo "panel": así uv no instala y desinstala Streamlit al alternar
    # entre el pipeline y el panel.
    if ($args.Count -gt 0 -and $args[0] -eq 'panel') {
        # Panel con menú en el navegador: http://localhost:8501  (Ctrl+C para cerrarlo)
        Start-Job { Start-Sleep 4; Start-Process 'http://localhost:8501' } | Out-Null
        uv run --group panel streamlit run app/panel.py
    } else {
        uv run --group panel cyl @args
    }
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
