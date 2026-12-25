-- Question 7: which 20 sellers recover the most revenue at risk?
-- Compares two ways of choosing them, against everything the ranked sellers could recover.
with sellers as (
    select
        *,
        row_number() over (order by is_ranked desc, revenue_at_risk desc, seller_id asc) as position_by_size
    from {{ ref('seller_scorecard') }}
)

select
    'top 20 by recoverable revenue' as choice, count(*) as sellers, sum(revenue) as revenue,
    sum(revenue_at_risk) as revenue_at_risk, sum(recoverable_revenue) as recoverable_revenue
from sellers
where is_top_20 = 1
union all
select 'top 20 by revenue at risk', count(*), sum(revenue), sum(revenue_at_risk), sum(recoverable_revenue)
from sellers
where position_by_size <= 20
union all
select 'all ranked sellers', count(*), sum(revenue), sum(revenue_at_risk), sum(recoverable_revenue)
from sellers
where is_ranked = 1
union all
select 'all sellers', count(*), sum(revenue), sum(revenue_at_risk), null
from sellers
