-- Oro: una fila por ciudad y día con contaminación (media de sus estaciones urbanas) y clima.
-- Umbrales: guías diarias de la OMS 2021 (PM2,5 15, PM10 45, NO2 25 µg/m³).
with aire as (
    select
        ciudad,
        fecha,
        round(avg(co_mg_m3), 2)   as co_mg_m3,
        round(avg(no2_ug_m3), 1)  as no2_ug_m3,
        round(avg(o3_ug_m3), 1)   as o3_ug_m3,
        round(avg(pm10_ug_m3), 1) as pm10_ug_m3,
        round(avg(pm25_ug_m3), 1) as pm25_ug_m3,
        round(avg(so2_ug_m3), 1)  as so2_ug_m3,
        count(distinct estacion_id) as n_estaciones
    from {{ ref('slv_aire_diario') }}
    where ciudad is not null
    group by ciudad, fecha
),

calendario as (
    -- todas las combinaciones ciudad-día que tienen aire o clima
    select ciudad, fecha from aire
    union
    select ciudad, fecha from {{ ref('slv_clima_diario') }}
)

select
    k.ciudad,
    c.provincia,
    k.fecha,
    year(k.fecha)  as anio,
    month(k.fecha) as mes,
    a.co_mg_m3, a.no2_ug_m3, a.o3_ug_m3, a.pm10_ug_m3, a.pm25_ug_m3, a.so2_ug_m3,
    coalesce(a.n_estaciones, 0) as n_estaciones,
    cl.temp_max_c, cl.temp_min_c, cl.temp_media_c, cl.precipitacion_mm,
    a.pm25_ug_m3 > 15 as supera_oms_pm25,
    a.pm10_ug_m3 > 45 as supera_oms_pm10,
    a.no2_ug_m3  > 25 as supera_oms_no2
from calendario k
join {{ ref('ciudades') }} c on c.ciudad = k.ciudad
left join aire a on a.ciudad = k.ciudad and a.fecha = k.fecha
left join {{ ref('slv_clima_diario') }} cl on cl.ciudad = k.ciudad and cl.fecha = k.fecha
