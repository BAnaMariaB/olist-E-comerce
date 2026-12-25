{% macro days_between(start_at, end_at) -%}
    (extract(epoch from {{ end_at }} - {{ start_at }}) / 86400)::numeric(8, 2)
{%- endmacro %}
