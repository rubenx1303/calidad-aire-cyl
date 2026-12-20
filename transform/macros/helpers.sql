{# Esquemas con el nombre exacto (bronze, silver, gold) en lugar de main_bronze... #}
{% macro generate_schema_name(custom_schema_name, node) -%}
    {{ custom_schema_name if custom_schema_name else target.schema }}
{%- endmacro %}

{# "Salamanca 5", "Salamanca5" y "SALAMANCA 5" son la misma estación: salamanca5 #}
{% macro estacion_id(col) -%}
    regexp_replace(lower(strip_accents(trim({{ col }}))), '[^a-z0-9]', '', 'g')
{%- endmacro %}

{# Clave de ciudad: quita el número o numeral romano final (salamanca5 -> salamanca, avilaii -> avila) #}
{% macro clave_ciudad(estacion_id_col) -%}
    regexp_replace({{ estacion_id_col }}, '([0-9]+|i+)$', '')
{%- endmacro %}

{# Máximo físicamente razonable de una media diaria/horaria. Por encima es un fallo del sensor
   (p. ej. Burgos1 en 1997 dio ozono de 700-990 µg/m³; lo detectó el aviso de bronce). #}
{% macro maximo(contaminante) -%}
    {{ {'co_mg_m3': 50, 'no_ug_m3': 1000, 'no2_ug_m3': 400, 'o3_ug_m3': 400,
        'pm10_ug_m3': 1000, 'pm25_ug_m3': 500, 'so2_ug_m3': 1000}[contaminante] }}
{%- endmacro %}

{# Negativos y valores por encima del máximo físico pasan a NULL en plata #}
{% macro limpio(expr, contaminante=none) -%}
    {%- set c = contaminante or expr -%}
    case when {{ expr }} between 0 and {{ maximo(c) }} then cast({{ expr }} as double) end
{%- endmacro %}
