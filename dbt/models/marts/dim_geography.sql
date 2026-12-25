{{ config(grants={'+select': ['marts_regional']}) }}

select
    places.zip_code_prefix,
    places.city,
    places.state,
    states.region,
    coordinates.latitude,
    coordinates.longitude,
    (coordinates.zip_code_prefix is not null)::integer as has_coordinates
from {{ ref('int_zip_places') }} as places
inner join {{ ref('dim_state') }} as states using (state)
left join {{ ref('int_zip_coordinates') }} as coordinates using (zip_code_prefix)
