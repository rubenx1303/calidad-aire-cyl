-- Plata: media diaria por estación, uniendo las tres fuentes de la Junta.
-- Prioridad: datos diarios oficiales > media calculada a partir de los horarios.
{% set contaminantes = ['co_mg_m3', 'no_ug_m3', 'no2_ug_m3', 'o3_ug_m3', 'pm10_ug_m3', 'pm25_ug_m3', 'so2_ug_m3'] %}

with oficial as (
    select fecha, estacion, provincia,
        {% for c in contaminantes %}{{ limpio(c) }} as {{ c }}, {% endfor %}
        'junta_historico' as origen, 1 as prioridad
    from {{ ref('brz_aire_historico_diario') }}

    union all

    select fecha, estacion, provincia,
        {% for c in contaminantes %}{{ limpio(c) }} as {{ c }}, {% endfor %}
        'junta_diario' as origen, 1 as prioridad
    from {{ ref('brz_aire_diario') }}
),

calculado as (
    -- media de los horarios; solo se da por buena con al menos 18 horas válidas (75 %)
    select fecha, any_value(estacion) as estacion, any_value(provincia) as provincia,
        {% for c in contaminantes %}
        case when count({{ c }}) >= 18 then round(avg({{ c }}), {{ 2 if c == 'co_mg_m3' else 0 }}) end as {{ c }},
        {% endfor %}
        'calculado_horario' as origen, 2 as prioridad
    from {{ ref('slv_aire_horario') }}
    group by fecha, estacion_id
),

unido as (
    select *, {{ estacion_id('estacion') }} as estacion_id from oficial
    union all
    select *, {{ estacion_id('estacion') }} as estacion_id from calculado
)

select
    u.fecha,
    u.estacion_id,
    u.estacion,
    u.provincia,
    m.ciudad,
    {% for c in contaminantes %}u.{{ c }},{% endfor %}
    u.origen
from unido u
left join {{ ref('estaciones_ciudad') }} m
    on m.clave = {{ clave_ciudad('u.estacion_id') }}
where u.fecha is not null and u.estacion_id <> ''
qualify row_number() over (partition by u.fecha, u.estacion_id order by u.prioridad, u.origen) = 1
