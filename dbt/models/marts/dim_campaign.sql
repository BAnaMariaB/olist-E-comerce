{{ config(tags=['synthetic']) }}

select
    campaign_id,
    campaign_name,
    channel,
    start_date,
    end_date,
    budget_brl
from {{ ref('stg_crm_campaigns') }}
