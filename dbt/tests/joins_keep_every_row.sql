-- Fan-out guard: no join between raw and the marts may drop or repeat a row.
-- `expected` is counted before the join, `found` after it.
with raw_items as (
    select distinct order_id, order_item_id, product_id, seller_id from {{ source('raw', 'order_items') }}
),

raw_zips as (
    select customer_zip_code_prefix as zip_code_prefix from {{ source('raw', 'customers') }}
    union
    select seller_zip_code_prefix from {{ source('raw', 'sellers') }}
    union
    select geolocation_zip_code_prefix from {{ source('raw', 'geolocation') }}
),

compared as (
    select
        'int_orders' as model,
        (select count(distinct order_id) from {{ source('raw', 'orders') }}) as expected,
        (select count(*) from {{ ref('int_orders') }}) as found
    union all
    select
        'fct_orders',
        (select count(distinct order_id) from {{ source('raw', 'orders') }}),
        (select count(*) from {{ ref('fct_orders') }})
    union all
    select
        'fct_order_items',
        (select count(*) from raw_items),
        (select count(*) from {{ ref('fct_order_items') }})
    union all
    select
        'fct_seller_orders',
        (select count(*) from (select distinct order_id, seller_id from raw_items) as pairs),
        (select count(*) from {{ ref('fct_seller_orders') }})
    union all
    select
        'fct_category_orders',
        (
            select count(*)
            from (
                select distinct raw_items.order_id, products.product_category_name
                from raw_items
                left join (
                    select distinct product_id, product_category_name from {{ source('raw', 'products') }}
                ) as products using (product_id)
            ) as pairs
        ),
        (select count(*) from {{ ref('fct_category_orders') }})
    union all
    select
        'dim_product',
        (select count(distinct product_id) from {{ source('raw', 'products') }}),
        (select count(*) from {{ ref('dim_product') }})
    union all
    select
        'dim_seller',
        (select count(distinct seller_id) from {{ source('raw', 'sellers') }}),
        (select count(*) from {{ ref('dim_seller') }})
    union all
    select
        'dim_customer',
        (select count(distinct customer_unique_id) from {{ source('raw', 'customers') }}),
        (select count(*) from {{ ref('dim_customer') }})
    union all
    select
        'dim_geography',
        (select count(*) from raw_zips),
        (select count(*) from {{ ref('dim_geography') }})
    union all
    select
        'seller_scorecard',
        (
            select count(*) from {{ ref('dim_seller') }}
            where order_count > 0
        ),
        (select count(*) from {{ ref('seller_scorecard') }})
)

select * from compared
where expected <> found
