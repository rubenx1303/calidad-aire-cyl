-- Plata: datos horarios limpios, una fila por estación y hora con un contaminante por columna.
with ultima_carga as (
    -- si una misma hora se descargó varias veces, nos quedamos con la última versión
    select *
    from {{ ref('brz_aire_horario') }}
    qualify row_number() over (
        partition by dia, hora, idestacion, contaminantes
        order by _ingested_at desc
    ) = 1
),

pivotado as (
    -- formato largo (un contaminante por fila) -> ancho (un contaminante por columna)
    select
        cast(dia as date)                       as fecha,
        cast(left(hora, 2) as integer)          as hora,
        {{ estacion_id('nombreestacion') }}     as estacion_id,
        any_value(nombreestacion)               as estacion,
        any_value(nombreprovincia)              as provincia,
        max(case when contaminantes = 'CO (mg/m3)'   then {{ limpio('valor', 'co_mg_m3') }} end) as co_mg_m3,
        max(case when contaminantes = 'NO (ug/m3)'   then {{ limpio('valor', 'no_ug_m3') }} end) as no_ug_m3,
        max(case when contaminantes = 'NO2 (ug/m3)'  then {{ limpio('valor', 'no2_ug_m3') }} end) as no2_ug_m3,
        max(case when contaminantes = 'O3 (ug/m3)'   then {{ limpio('valor', 'o3_ug_m3') }} end) as o3_ug_m3,
        max(case when contaminantes = 'PM10 (ug/m3)' then {{ limpio('valor', 'pm10_ug_m3') }} end) as pm10_ug_m3,
        max(case when contaminantes = 'PM25 (ug/m3)' then {{ limpio('valor', 'pm25_ug_m3') }} end) as pm25_ug_m3,
        max(case when contaminantes = 'SO2 (ug/m3)'  then {{ limpio('valor', 'so2_ug_m3') }} end) as so2_ug_m3,
        max(_ingested_at)                       as _ingested_at
    from ultima_carga
    group by 1, 2, 3
)

select p.*, m.ciudad
from pivotado p
left join {{ ref('estaciones_ciudad') }} m
    on m.clave = {{ clave_ciudad('p.estacion_id') }}
