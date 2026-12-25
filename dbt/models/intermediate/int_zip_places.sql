-- City and state per zip prefix. Customer and seller rows are more consistent than
-- the geolocation file, so they decide wherever they cover the prefix.
with places as (
    select zip_code_prefix, city, state, 1 as priority from {{ ref('stg_customers') }}
    union all
    select zip_code_prefix, city, state, 1 from {{ ref('stg_sellers') }}
    union all
    select zip_code_prefix, city, state, 2 from {{ ref('stg_geolocation') }}
),

counted as (
    select zip_code_prefix, city, state, priority, count(*) as row_count
    from places
    group by zip_code_prefix, city, state, priority
)

select distinct on (zip_code_prefix)
    zip_code_prefix,
    city,
    state
from counted
order by zip_code_prefix asc, priority asc, row_count desc, city asc, state asc
