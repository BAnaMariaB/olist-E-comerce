{{ config(tags=['synthetic']) }}

-- The tier is the current one, on purpose: the invented deals were drawn from it.
-- A deal is only lost after a proposal (generation rule), so every stage but prospect has had one.
select
    deals.opportunity_id,
    deals.account_id,
    accounts.seller_id,
    accounts.tier,
    deals.owner,
    deals.stage,
    deals.created_date,
    deals.close_date,
    deals.amount_brl,
    (deals.stage <> 'prospect')::integer as has_proposal,
    (deals.stage in ('won', 'lost'))::integer as is_decided,
    (deals.stage = 'won')::integer as is_won,
    case when deals.stage = 'won' then deals.amount_brl else 0 end as won_amount_brl,
    case when deals.stage in ('prospect', 'proposal') then deals.amount_brl else 0 end as open_amount_brl
from {{ ref('stg_crm_opportunities') }} as deals
inner join {{ ref('dim_account') }} as accounts using (account_id)
where accounts.is_current = 1
