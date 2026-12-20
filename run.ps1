# Ejecuta el pipeline en local dejando lo pesado fuera de OneDrive.
#   .\run.ps1 backfill   -> descarga el histórico (una sola vez)
#   .\run.ps1 daily      -> descarga lo de hoy y transforma (lo que hace GitHub Actions)
#   .\run.ps1 transform  -> solo dbt (plata y oro + tests)
# Entorno de Python, caché de uv, base DuckDB y temporales de dbt van a $LocalDir.

$LocalDir = 'D:\dev\calidad-aire-cyl'
$UvCache  = 'D:\dev\uv-cache'

if (-not (Test-Path 'D:\')) {
    Write-Warning 'No encuentro el disco D:. Uso la carpeta .local dentro del proyecto.'
    $LocalDir = Join-Path $PSScriptRoot '.local'
    $UvCache  = Join-Path $LocalDir 'uv-cache'
}
New-Item -ItemType Directory -Force $LocalDir, $UvCache | Out-Null

$env:UV_PROJECT_ENVIRONMENT = Join-Path $LocalDir '.venv'
$env:UV_CACHE_DIR           = $UvCache
$env:CYL_DUCKDB_PATH        = Join-Path $LocalDir 'cyl.duckdb'
$env:DBT_TARGET_PATH        = Join-Path $LocalDir 'dbt-target'
$env:DBT_LOG_PATH           = Join-Path $LocalDir 'dbt-logs'
$env:PYTHONUTF8             = '1'

Push-Location $PSScriptRoot
try {
    uv run cyl @args
    exit $LASTEXITCODE
} finally {
    Pop-Location
}
