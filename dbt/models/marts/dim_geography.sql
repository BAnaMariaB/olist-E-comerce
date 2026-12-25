select
    places.zip_code_prefix,
    places.city,
    places.state,
    coordinates.latitude,
    coordinates.longitude,
    (coordinates.zip_code_prefix is not null)::integer as has_coordinates
from {{ ref('int_zip_places') }} as places
left join {{ ref('int_zip_coordinates') }} as coordinates using (zip_code_prefix)
