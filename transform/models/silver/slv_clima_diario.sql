-- Plata: clima diario por ciudad, tipado y sin duplicados.
select
    ciudad,
    cast(fecha as date)                 as fecha,
    cast(temperature_2m_max as double)  as temp_max_c,
    cast(temperature_2m_min as double)  as temp_min_c,
    cast(temperature_2m_mean as double) as temp_media_c,
    cast(precipitation_sum as double)   as precipitacion_mm,
    _ingested_at
from {{ ref('brz_clima_diario') }}
where fecha is not null
qualify row_number() over (partition by ciudad, fecha order by _ingested_at desc) = 1
