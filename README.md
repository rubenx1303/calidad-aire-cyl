# Calidad del aire y clima en Castilla y León

Pipeline de datos abiertos con arquitectura **medallion** (bronce → plata → oro), hecho en local y
con coste **0 €**. Descarga cada día la contaminación de las estaciones de la Junta de Castilla y León
y el clima (temperatura y lluvia) de 13 ciudades. Después los limpia, los agrega por ciudad y día
y comprueba la calidad de los datos con tests.

![Portada del panel](docs/capturas/inicio.jpg)

| El tiempo y el aire en cada ciudad | El recorrido del dato por las capas |
|---|---|
| ![Tarjetas de ciudad](docs/capturas/ciudades.jpg) | ![Flujo bronce, plata y oro](docs/capturas/flujo.jpg) |

![Evolución de PM10 en Salamanca](docs/capturas/salamanca.jpg)

## Arquitectura

```
APIs públicas                 Bronce (Parquet)          Plata (DuckDB)          Oro (DuckDB + ficheros)
─────────────                 ────────────────          ──────────────          ───────────────────────
Junta CyL · histórico diario ─► aire_historico_diario ┐
Junta CyL · diario año actual ─► aire_diario           ├─► slv_aire_diario ─────┐
Junta CyL · día en curso (h)  ─► aire_horario ──────────► slv_aire_horario ──┘    ├─► gld_ciudad_dia ─► gld_ciudad_mes
Junta CyL · estaciones        ─► estaciones ────────────► slv_estaciones         │         │
Open-Meteo (ERA5)             ─► clima_diario ──────────► slv_clima_diario ──────┘         ▼
                                                                                 data/gold/*.parquet|csv
                                                                                 → Power BI Desktop / Astro
```

| Capa | Qué contiene | Dónde |
|---|---|---|
| **Bronce** | Datos tal cual llegan + `_source` y `_ingested_at`. Solo se reescribe si hay cambios. | `data/bronze/` (Parquet) y vistas `bronze.*` |
| **Plata** | Tipos correctos, nombres de estación normalizados, negativos a NULL, sin duplicados, contaminantes en columnas, estación asignada a ciudad. | esquema `silver` |
| **Oro** | Ciudad × día (contaminación media + clima + superación de la guía OMS) y resumen mensual. | esquema `gold` y `data/gold/` (se regenera, no se versiona) |

### Equivalencia con Microsoft Fabric

| Fabric | Este proyecto |
|---|---|
| Lakehouse (Files + Tables) | Parquet en `data/bronze` + DuckDB |
| Notebook / Dataflow de ingesta | `src/cyl_pipeline/ingest.py` |
| Transformaciones SQL | dbt (`transform/`) |
| Data Pipeline programado | GitHub Actions (`.github/workflows/pipeline.yml`) |
| Data quality / alertas | Tests de dbt (errores paran el pipeline; avisos quedan en el log) |
| Informe Power BI | Power BI Desktop sobre `data/gold/*.parquet` |

## Fuentes

- [Datos abiertos de la Junta de Castilla y León](https://analisis.datosabiertos.jcyl.es): calidad del aire
  (histórico diario 1997-2025, diario del año en curso, horario del día en curso, estaciones).
- [Open-Meteo](https://open-meteo.com) (reanálisis ERA5, CC BY 4.0): temperatura máx./mín./media y precipitación diaria.
  Es gratis y no pide clave. AEMET OpenData se puede añadir más adelante con una API key gratuita.

## Uso en local (Windows)

Requisitos: [uv](https://docs.astral.sh/uv/). `run.ps1` deja el entorno de Python, la base DuckDB y los
temporales de dbt en `C:\dev\calidad-aire-cyl` para que no pasen por OneDrive.

```powershell
.\run.ps1 backfill    # primera vez: histórico completo + transformación (unos minutos)
.\run.ps1 daily       # lo que hace GitHub Actions: descarga lo nuevo y transforma
.\run.ps1 transform   # solo plata, oro y tests
```

## Panel con menú

```powershell
.\run.ps1 panel       # o doble clic en "Abrir panel.cmd". Abre http://localhost:8501 (Ctrl+C en la terminal para cerrarlo)
```

Aplicación local (Streamlit) con menú lateral:

- **Inicio:** el tiempo y la calidad del aire de cada ciudad (estilo app del tiempo) y el flujo animado bronce → plata → oro.
- **Cómo funciona:** sigue un dato real de una ciudad y un día por cada capa, con las filas y el SQL de cada paso.
- **Ejecutar:** lanza el pipeline con un botón y muestra el registro en vivo.
- **Explorar capas:** tablas de bronce, plata y oro, con el SQL de dbt que las crea.
- **Panel por ciudad:** evolución mensual con la guía OMS, temperatura, lluvia y comparativa entre ciudades.
- **Calidad:** resultado de cada test de la última ejecución.

### Con Power BI Desktop (opcional, gratis)

1. Instala Power BI Desktop desde Microsoft Store (gratis; **no** publiques en Power BI Service, que es de pago).
2. *Obtener datos → Parquet* → `data/gold/gld_ciudad_dia.parquet` y `data/gold/gld_ciudad_mes.parquet`.
3. Tras `.\run.ps1 daily`, pulsa *Actualizar* en Power BI.

## Tests de calidad

Patrón: **bronce detecta, plata limpia, y en plata ya no se tolera nada raro.**

- **Avisos en bronce (no paran el pipeline):** valores fuera de rango físico tal como llegan de la fuente.
  Ejemplo real: el sensor de ozono de Burgos1 dio 38 días de 700-990 µg/m³ en 1997.
- **Errores en plata y oro (paran el pipeline):** claves únicas, nulos en claves, valores aceptados,
  integridad ciudad ↔ catálogo, rangos tras la limpieza y **datos que dejan de llegar**
  (`tests/aviso_datos_recientes.sql`).
- **Avisos de negocio:** máxima < mínima y **picos anómalos** de PM10 (más de 4 veces la mediana
  de los 30 días anteriores; puede ser polvo sahariano o un sensor estropeado).

Si el pipeline falla en GitHub Actions, GitHub te avisa por email.

## Decisiones y limitaciones

- **Ciudad de una estación:** se quita el número final del nombre (`Salamanca5` → `salamanca`) y se cruza
  con `transform/seeds/estaciones_ciudad.csv`. Las estaciones rurales e industriales (centrales térmicas,
  fábricas) no se asignan a ninguna ciudad.
- **Media diaria desde horarios:** solo se da por buena con al menos 18 horas válidas (75 %).
  Es la media aritmética, no el indicador oficial de cada contaminante (p. ej. O₃ usa máxima octohoraria).
- **Hueco de datos:** el diario oficial de 2026 llega hasta el 16/08/2026 y la captura horaria empezó el
  20/12/2026. Ese hueco se rellenará si la Junta actualiza su dataset diario.
- **Umbrales OMS 2021 (24 h):** PM2,5 15 µg/m³, PM10 45 µg/m³, NO₂ 25 µg/m³.
