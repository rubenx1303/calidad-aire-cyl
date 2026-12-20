-- Avisa si las fuentes han dejado de llegar (la API cambió, se cayó, etc.).
-- Devuelve una fila por fuente atrasada; con filas, el test falla.
{{ config(severity='error', error_if='>0') }}

select 'aire_horario (Junta)' as fuente, max(fecha) as ultimo_dato
from {{ ref('slv_aire_horario') }}
having max(fecha) < current_date - interval 2 day

union all

select 'clima (Open-Meteo)', max(fecha)
from {{ ref('slv_clima_diario') }}
having max(fecha) < current_date - interval 4 day
