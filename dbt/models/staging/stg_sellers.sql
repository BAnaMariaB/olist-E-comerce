select
    seller_id,
    seller_zip_code_prefix as zip_code_prefix,
    seller_city as city,
    seller_state as state
from ({{ latest_version('sellers', ['seller_id']) }}) as latest
