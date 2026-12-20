-- La máxima nunca puede ser menor que la mínima.
{{ config(severity='warn') }}

select ciudad, fecha, temp_max_c, temp_min_c
from {{ ref('slv_clima_diario') }}
where temp_max_c < temp_min_c
