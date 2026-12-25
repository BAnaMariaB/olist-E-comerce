-- The source has no key: many points per zip prefix, some repeated.
select
    geolocation_zip_code_prefix as zip_code_prefix,
    geolocation_lat::double precision as latitude,
    geolocation_lng::double precision as longitude,
    geolocation_city as city,
    geolocation_state as state
from {{ source('raw', 'geolocation') }}
