select
    product_category_name as category_portuguese,
    product_category_name_english as category_english
from ({{ latest_version('category_translation', ['product_category_name']) }}) as latest

union all

-- The two categories that the source file does not translate.
select
    product_category_name,
    product_category_name_english
from {{ ref('category_translation_additions') }}
