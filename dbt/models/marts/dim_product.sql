{{ config(grants={'+select': ['marts_regional']}) }}

select
    products.product_id,
    products.category_portuguese,
    case when products.category_portuguese = 'unknown' then 'unknown'
        else translation.category_english
    end as category,
    products.product_photos_count,
    products.product_description_length,
    products.product_weight_g,
    products.product_length_cm,
    products.product_height_cm,
    products.product_width_cm
from {{ ref('stg_products') }} as products
left join {{ ref('stg_category_translation') }} as translation using (category_portuguese)
