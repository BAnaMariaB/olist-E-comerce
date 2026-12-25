-- Question 6: which RFM segments justify a retention budget?
-- Builds the segments as they stood on 28 February 2018, with the rules of int_customer_purchases,
-- then counts what each one bought in the next 180 days without any campaign that we know of.
with history as (
    select
        customer_unique_id,
        count(*) as purchase_count,
        max(purchase_date) as last_purchase_date,
        sum(revenue) as revenue
    from {{ ref('fct_orders') }}
    where is_revenue_status = 1 and purchase_date <= '2018-02-28'
    group by customer_unique_id
),

scored as (
    select
        *,
        ceil(5 * cume_dist() over (order by last_purchase_date)) as recency_score,
        ceil(5 * cume_dist() over (order by revenue)) as monetary_score
    from history
),

segmented as (
    select
        customer_unique_id,
        case
            when purchase_count >= 2 and recency_score >= 4 then 'repeat, recent'
            when purchase_count >= 2 then 'repeat, lapsed'
            when recency_score >= 4 and monetary_score >= 4 then 'one-time, recent, high value'
            when recency_score >= 4 then 'one-time, recent, lower value'
            when monetary_score >= 4 then 'one-time, lapsed, high value'
            else 'one-time, lapsed, lower value'
        end as segment
    from scored
),

next_180_days as (
    select customer_unique_id, sum(revenue) as revenue
    from {{ ref('fct_orders') }}
    where is_revenue_status = 1 and purchase_date between date '2018-03-01' and date '2018-02-28' + 180
    group by customer_unique_id
)

select
    segmented.segment,
    count(*) as customers,
    count(next_180_days.customer_unique_id) as came_back,
    round(100.0 * count(next_180_days.customer_unique_id) / count(*), 2) as percent_back,
    round(sum(next_180_days.revenue)) as next_revenue,
    round(sum(next_180_days.revenue) / count(*), 2) as next_revenue_per_customer
from segmented
left join next_180_days using (customer_unique_id)
group by segmented.segment
order by next_revenue_per_customer desc
