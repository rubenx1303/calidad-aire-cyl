-- Plata: catálogo de estaciones con su ciudad (si es urbana).
select
    {{ estacion_id('e.estacion') }}     as estacion_id,
    e.estacion,
    e.provincia,
    e.localizacion,
    e.operativa = 'Si'                  as operativa,
    e.lat,
    e.long                              as lon,
    try_cast(e.altitud as double)       as altitud_m,
    m.ciudad
from {{ ref('brz_estaciones') }} e
left join {{ ref('estaciones_ciudad') }} m
    on m.clave = {{ clave_ciudad(estacion_id('e.estacion')) }}
qualify row_number() over (partition by estacion_id order by e.operativa = 'Si' desc) = 1
