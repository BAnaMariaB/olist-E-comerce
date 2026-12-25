{# In an incremental run, keep only the orders with a row in the batch being loaded: a new or changed order,
   a payment or a review. Their rows in the fact are replaced; every other row stays as it is.
   Without the batch_id variable, the batch is the latest one. #}
{% macro only_changed_orders(order_id) -%}
    {%- if is_incremental() -%}
        {%- set batch -%}
            {%- if var('batch_id', none) -%} '{{ var("batch_id") }}'
            {%- else -%} (select max(_batch_id) from {{ source('raw', 'orders') }})
            {%- endif -%}
        {%- endset -%}
where {{ order_id }} in (
    select order_id from {{ source('raw', 'orders') }} where _batch_id = {{ batch }}
    union
    select order_id from {{ source('raw', 'order_payments') }} where _batch_id = {{ batch }}
    union
    select order_id from {{ source('raw', 'order_reviews') }} where _batch_id = {{ batch }}
)
    {%- endif -%}
{%- endmacro %}
