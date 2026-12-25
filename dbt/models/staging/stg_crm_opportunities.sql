{{ config(tags=['synthetic']) }}

select
    opportunity_id,
    account_id,
    stage,
    amount_brl::numeric(12, 2) as amount_brl,
    created_at::date as created_date,
    close_date::date as close_date,
    owner
from ({{ latest_version('crm_opportunities', ['opportunity_id'], 'crm') }}) as latest
