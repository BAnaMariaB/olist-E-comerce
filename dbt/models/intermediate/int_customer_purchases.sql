-- One row per person with at least one order that counts as revenue.
with purchases as (
    select
        orders.customer_unique_id,
        count(*) as purchase_count,
        min(orders.purchased_at)::date as first_purchase_date,
        max(orders.purchased_at)::date as last_purchase_date,
        coalesce(sum(items.items_price + items.items_freight), 0) as revenue
    from {{ ref('int_orders') }} as orders
    left join {{ ref('int_order_item_totals') }} as items using (order_id)
    where orders.is_revenue_status = 1
    group by orders.customer_unique_id
),

scored as (
    select
        *,
        -- Age is counted from the last purchase in the data, not from today.
        max(last_purchase_date) over () - last_purchase_date as recency_days,
        -- Fifths of customers, 5 is best. Equal values always get the same score.
        ceil(5 * cume_dist() over (order by last_purchase_date))::integer as recency_score,
        ceil(5 * cume_dist() over (order by revenue))::integer as monetary_score
    from purchases
)

select
    *,
    case
        when purchase_count >= 2 and recency_score >= 4 then 'repeat, recent'
        when purchase_count >= 2 then 'repeat, lapsed'
        when recency_score >= 4 and monetary_score >= 4 then 'one-time, recent, high value'
        when recency_score >= 4 then 'one-time, recent, lower value'
        when monetary_score >= 4 then 'one-time, lapsed, high value'
        else 'one-time, lapsed, lower value'
    end as rfm_segment
from scored
