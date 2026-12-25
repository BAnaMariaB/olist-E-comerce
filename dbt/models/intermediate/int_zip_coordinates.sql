-- Average position per zip prefix, ignoring points that lie outside Brazil.
select
    zip_code_prefix,
    avg(latitude) as latitude,
    avg(longitude) as longitude
from {{ ref('stg_geolocation') }}
where latitude between -34 and 5.5
    and longitude between -74 and -32
group by zip_code_prefix
