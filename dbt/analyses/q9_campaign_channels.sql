-- Question 9 (SYNTHETIC DATA, method demonstration): which channel converts best per BRL of budget?
-- Each wave splits its audience at random, so the channels can be compared directly.
-- The interval is the 95% margin around the conversion rate (normal approximation).
with channels as (
    select
        channel,
        sum(touches) as touches,
        sum(conversions) as conversions,
        sum(budget_brl) as budget_brl,
        sum(conversions)::numeric / sum(touches) as conversion_rate
    from {{ ref('campaign_scorecard') }}
    group by channel
),

measured as (
    select
        *,
        1.96 * sqrt(conversion_rate * (1 - conversion_rate) / touches) as margin
    from channels
)

select
    channel,
    touches,
    conversions,
    round(100 * conversion_rate, 3) as conversion_pct,
    round((100 * (conversion_rate - margin))::numeric, 3) as low_pct,
    round((100 * (conversion_rate + margin))::numeric, 3) as high_pct,
    round(budget_brl) as budget_brl,
    round(1000 * conversions / budget_brl, 1) as conversions_per_1000_brl,
    round(budget_brl / conversions, 2) as brl_per_conversion
from measured
order by conversions_per_1000_brl desc
