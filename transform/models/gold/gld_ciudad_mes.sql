-- Oro: resumen mensual por ciudad, pensado para el panel (evolución a largo plazo).
select
    ciudad,
    provincia,
    anio,
    mes,
    make_date(anio, mes, 1)              as mes_inicio,
    round(avg(no2_ug_m3), 1)             as no2_media,
    round(avg(o3_ug_m3), 1)              as o3_media,
    round(avg(pm10_ug_m3), 1)            as pm10_media,
    round(avg(pm25_ug_m3), 1)            as pm25_media,
    round(avg(temp_media_c), 1)          as temp_media_c,
    round(max(temp_max_c), 1)            as temp_max_c,
    round(min(temp_min_c), 1)            as temp_min_c,
    round(sum(precipitacion_mm), 1)      as precipitacion_mm,
    count(*) filter (where supera_oms_pm25) as dias_supera_oms_pm25,
    count(*) filter (where supera_oms_pm10) as dias_supera_oms_pm10,
    count(*) filter (where supera_oms_no2)  as dias_supera_oms_no2,
    count(*) filter (where n_estaciones > 0) as dias_con_datos_aire
from {{ ref('gld_ciudad_dia') }}
group by all
