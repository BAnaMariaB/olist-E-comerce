{{ config(tags=['synthetic']) }}

select
    campaign_id,
    name as campaign_name,
    channel,
    start_date::date as start_date,
    end_date::date as end_date,
    budget_brl::numeric(12, 2) as budget_brl
from ({{ latest_version('crm_campaigns', ['campaign_id'], 'crm') }}) as latest
