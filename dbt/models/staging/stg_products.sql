select
    product_id,
    coalesce(product_category_name, 'unknown') as category_portuguese,
    product_name_lenght::integer as product_name_length,
    product_description_lenght::integer as product_description_length,
    product_photos_qty::integer as product_photos_count,
    product_weight_g::integer as product_weight_g,
    product_length_cm::integer as product_length_cm,
    product_height_cm::integer as product_height_cm,
    product_width_cm::integer as product_width_cm
from ({{ latest_version('products', ['product_id']) }}) as latest
