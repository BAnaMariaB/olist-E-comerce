{{ config(tags=['synthetic']) }}

-- The joins in the marts must not lose or repeat rows, budget or conversions.
select *
from (
    values
        (
            'touches',
            (select count(*) from {{ ref('stg_crm_campaign_touches') }}),
            (select count(*) from {{ ref('fct_campaign_touches') }})
        ),
        (
            'scorecard touches',
            (select count(*) from {{ ref('stg_crm_campaign_touches') }}),
            (select sum(touches) from {{ ref('campaign_scorecard') }})
        ),
        (
            'scorecard conversions',
            (select sum(is_converted) from {{ ref('stg_crm_campaign_touches') }}),
            (select sum(conversions) from {{ ref('campaign_scorecard') }})
        ),
        (
            'scorecard budget',
            (select sum(budget_brl) from {{ ref('stg_crm_campaigns') }}),
            (select sum(budget_brl) from {{ ref('campaign_scorecard') }})
        ),
        (
            'tickets',
            (select count(*) from {{ ref('stg_crm_support_tickets') }}),
            (select count(*) from {{ ref('fct_support_tickets') }})
        ),
        (
            'deals',
            (select count(*) from {{ ref('stg_crm_opportunities') }}),
            (select count(*) from {{ ref('fct_opportunities') }})
        ),
        ('accounts', (select count(*) from {{ ref('stg_sellers') }}), (select sum(is_current) from {{ ref('dim_account') }})),
        (
            'contacts',
            (select count(distinct customer_unique_id) from {{ ref('stg_customers') }}),
            (select count(contact_id) from {{ ref('dim_customer') }})
        )
) as compared (what, expected, found)
where expected is distinct from found
