-- Question 1: why do review scores drop in November 2017, February 2018 and March 2018?
-- Splits the gap with the other months into two parts: a different mix (more late orders, other
-- categories, other sellers) and a different score within the same group.
-- Categories and sellers use the most expensive item, so that each order counts once.
with main_item as (
    select distinct on (items.order_id) items.order_id, items.seller_id, products.category
    from {{ ref('fct_order_items') }} as items
    inner join {{ ref('dim_product') }} as products using (product_id)
    order by items.order_id asc, items.price desc, items.order_item_number asc
),

reviewed as (
    select
        orders.review_score,
        to_char(orders.purchase_date, 'YYYY-MM') in ('2017-11', '2018-02', '2018-03') as is_low_month,
        orders.delivery_outcome,
        main_item.category,
        main_item.seller_id
    from {{ ref('fct_orders') }} as orders
    inner join {{ ref('dim_date') }} as dates on dates.date_day = orders.purchase_date
    inner join main_item using (order_id)
    where orders.has_review = 1 and dates.is_trend_period = 1
),

grouped as (
    select 'delivery outcome' as explanation, delivery_outcome as member, is_low_month, review_score from reviewed
    union all
    select 'category', category, is_low_month, review_score from reviewed
    union all
    select 'seller', seller_id, is_low_month, review_score from reviewed
),

scored as (
    select
        explanation,
        member,
        is_low_month,
        avg(review_score) as score,
        count(*)::numeric / sum(count(*)) over (partition by explanation, is_low_month) as share
    from grouped
    group by explanation, member, is_low_month
),

compared as (
    select
        explanation,
        coalesce(low.share, 0) - coalesce(other.share, 0) as share_change,
        -- A group seen in only one period has one score, so it can only add to the mix part.
        (coalesce(low.score, other.score) + coalesce(other.score, low.score)) / 2 as middle_score,
        (coalesce(low.share, 0) + coalesce(other.share, 0)) / 2 as middle_share,
        coalesce(low.score, other.score) - coalesce(other.score, low.score) as score_change
    from (
        select * from scored
        where is_low_month
    ) as low
    full join (
        select * from scored
        where not is_low_month
    ) as other
        using (explanation, member)
)

select
    explanation,
    round(sum(share_change * middle_score), 3) as from_mix,
    round(sum(score_change * middle_share), 3) as from_scores_within_groups,
    round(sum(share_change * middle_score + score_change * middle_share), 3) as total_gap,
    round(
        100 * sum(share_change * middle_score)
        / sum(share_change * middle_score + score_change * middle_share), 1
    ) as mix_percent
from compared
group by explanation
order by from_mix
