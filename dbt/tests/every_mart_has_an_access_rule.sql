-- What the regional teams can read must be split by region, or hold nothing about a region.
-- Everything else must be closed to them: the raw data, staging and the marts that add up all regions.
-- depends_on: {{ ref('fct_orders') }}, {{ ref('fct_order_items') }}, {{ ref('fct_seller_orders') }}
-- depends_on: {{ ref('fct_category_orders') }}, {{ ref('dim_customer') }}, {{ ref('dim_state') }}, {{ ref('dim_date') }}
-- depends_on: {{ ref('dim_product') }}, {{ ref('dim_geography') }}, {{ ref('security_user_region') }}
select
    tables.oid::regclass::text as readable_table,
    tables.relrowsecurity as is_restricted,
    count(policies.polname) as policies
from pg_class as tables
left join pg_policy as policies on tables.oid = policies.polrelid
where tables.relkind in ('r', 'v', 'm')
    and tables.relnamespace::regnamespace::text not in ('pg_catalog', 'information_schema')
    and has_schema_privilege('marts_regional', tables.relnamespace, 'usage')
    and has_table_privilege('marts_regional', tables.oid, 'select')
    -- Reference tables, the same for everyone.
    and tables.oid::regclass::text not in ('marts.dim_date', 'marts.dim_product', 'marts.dim_geography', 'marts.dim_state')
group by tables.oid, tables.relrowsecurity
having not tables.relrowsecurity or count(policies.polname) = 0
