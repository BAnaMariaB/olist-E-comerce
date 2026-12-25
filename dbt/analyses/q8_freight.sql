-- Question 8: where is freight heavy, and does it go with worse orders?
-- Compares orders of one item that arrived on time, within the same price band, so that price and
-- delays do not explain the difference.
with single_items as (
    select
        orders.review_score,
        orders.has_review,
        items.is_high_freight,
        case
            when items.price < 30 then '1. under R$ 30'
            when items.price < 60 then '2. R$ 30 to 60'
            when items.price < 100 then '3. R$ 60 to 100'
            else '4. R$ 100 or more'
        end as price_band
    from {{ ref('fct_order_items') }} as items
    inner join {{ ref('fct_orders') }} as orders using (order_id)
    where orders.item_count = 1 and orders.delivery_outcome = 'on time'
)

select
    price_band,
    round(100 * avg(is_high_freight), 1) as percent_high_freight,
    sum(has_review) filter (where is_high_freight = 1) as reviews_high_freight,
    round(avg(review_score) filter (where is_high_freight = 1), 2) as score_high_freight,
    sum(has_review) filter (where is_high_freight = 0) as reviews_other,
    round(avg(review_score) filter (where is_high_freight = 0), 2) as score_other
from single_items
group by price_band
order by price_band
