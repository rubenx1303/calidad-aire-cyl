-- Avisa de saltos raros: PM10 diario más de 4 veces la mediana de los 30 días anteriores.
-- Puede ser un episodio real (polvo sahariano, incendio) o un fallo del sensor: hay que mirarlo.
-- Solo revisa los últimos 30 días para no repetir avisos antiguos.
{{ config(severity='warn') }}

with base as (
    select
        ciudad, fecha, pm10_ug_m3,
        median(pm10_ug_m3) over (
            partition by ciudad order by fecha
            rows between 30 preceding and 1 preceding
        ) as mediana_30d
    from {{ ref('gld_ciudad_dia') }}
    where pm10_ug_m3 is not null
)

select *
from base
where fecha >= current_date - interval 30 day
  and pm10_ug_m3 > 50
  and pm10_ug_m3 > 4 * mediana_30d
