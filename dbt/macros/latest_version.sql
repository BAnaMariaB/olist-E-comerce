{# One row per key: the one from the latest batch. With a single batch it changes nothing.
   Ordered by batch, not by load time, so reloading an old month cannot win over a newer one. #}
{% macro latest_version(table, key, source_name='raw') -%}
    select distinct on ({{ key | join(', ') }}) *
    from {{ source(source_name, table) }}
    order by {{ key | join(', ') }}, _batch_id desc
{%- endmacro %}
