{{ config(grants={'+select': ['marts_regional']}) }}

select
    state,
    state_name,
    region
from {{ ref('state_regions') }}
