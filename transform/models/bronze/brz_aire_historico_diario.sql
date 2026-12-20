-- Capa bronce: vista directa sobre los Parquet, sin transformar.
select * from {{ source('bronce', 'aire_historico_diario') }}
