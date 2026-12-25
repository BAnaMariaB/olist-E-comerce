{{ config(tags=['synthetic']) }}

-- Inactive sellers have no open deal, and a close date exists only for decided deals.
select deals.opportunity_id
from {{ ref('fct_opportunities') }} as deals
inner join {{ ref('dim_account') }} as accounts using (account_id)
where accounts.is_current = 1
    and (
        (deals.is_decided = 0 and accounts.is_active = 0)
        or (deals.is_decided = 1) <> (deals.close_date is not null)
        or deals.close_date < deals.created_date
        or deals.created_date < accounts.onboarding_date
    )
