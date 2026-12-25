-- KPI dispute: revenue from items (the official figure) against the sum of all payments.
-- Every order falls under exactly one cause, so the causes add up to the whole gap.
with labelled as (
    select
        order_id,
        revenue,
        coalesce(payment_total, 0) as paid,
        coalesce(payment_total, 0) - revenue as gap,
        sum(coalesce(payment_total, 0) - revenue) over () as total_gap,
        case
            when is_revenue_status = 0 then '1. ' || order_status || ' orders: paid, but not counted as revenue'
            when payment_total is null then '6. no payment in the source'
            when item_count = 0 then '5. no items in the source'
            when payment_total = revenue then '7. no difference'
            when abs(payment_total - revenue) <= 0.05 then '4. rounding, up to 5 cents'
            when payment_total < revenue then '3. paid less than the items'
            when max_installments > 1 then '2a. paid more than the items, in installments'
            else '2b. paid more than the items, in one go'
        end as cause
    from {{ ref('fct_orders') }}
)

select
    coalesce(cause, 'all orders') as cause,
    count(*) as orders,
    sum(revenue) as revenue_from_items,
    sum(paid) as revenue_from_payments,
    sum(gap) as gap,
    round(100 * sum(gap) / max(total_gap), 2) as percent_of_gap
from labelled
group by rollup (cause)
order by grouping(cause), cause
