{{ config(tags=['synthetic']) }}

-- One row per campaign. A budget belongs to the campaign, so summing it here cannot count it twice.
with results as (
    select
        campaign_id,
        count(*) as touches,
        sum(is_opened) as opens,
        sum(is_clicked) as clicks,
        sum(is_converted) as conversions
    from {{ ref('fct_campaign_touches') }}
    group by campaign_id
)

select
    campaigns.campaign_id,
    campaigns.campaign_name,
    campaigns.channel,
    campaigns.start_date,
    campaigns.end_date,
    coalesce(results.touches, 0) as touches,
    coalesce(results.opens, 0) as opens,
    coalesce(results.clicks, 0) as clicks,
    coalesce(results.conversions, 0) as conversions,
    campaigns.budget_brl,
    -- For readable rates: conversions per single BRL are tiny.
    campaigns.budget_brl / 1000 as budget_thousand_brl
from {{ ref('dim_campaign') }} as campaigns
left join results using (campaign_id)
