{{ config(tags=['synthetic']) }}

-- Type 1: one row per seller, with the current tier and owner only.
select
    accounts.account_id,
    accounts.seller_id,
    left(accounts.seller_id, 8) as seller_code,
    sellers.state as seller_state,
    accounts.tier,
    accounts.account_manager,
    accounts.status,
    (accounts.status = 'active')::integer as is_active,
    accounts.onboarding_date,
    accounts.updated_at
from {{ ref('stg_crm_accounts') }} as accounts
inner join {{ ref('dim_seller') }} as sellers using (seller_id)
