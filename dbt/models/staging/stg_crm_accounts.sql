{{ config(tags=['synthetic']) }}

select
    account_id,
    seller_id,
    tier,
    onboarding_date::date as onboarding_date,
    account_manager,
    status,
    updated_at::date as updated_at
from ({{ latest_version('crm_accounts', ['account_id'], 'crm') }}) as latest
