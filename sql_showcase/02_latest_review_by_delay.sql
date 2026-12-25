-- 2. How does the review score change with the delivery delay?
-- Shows: ROW_NUMBER to keep one row per key, bucketing with CASE, share of a total.
--
-- An order can have several reviews. Only the latest one counts. The ORDER BY must end in
-- something unique, otherwise ties are broken at random and the result changes between runs.
with ranked_reviews as (
    select
        order_id,
        review_score,
        row_number() over (
            partition by order_id
            order by review_created_at desc, review_answered_at desc, review_id asc
        ) as position
    from staging.stg_order_reviews
),

delays as (
    select
        reviews.review_score,
        -- date - date gives whole days. Negative means before the promised day.
        orders.delivered_at::date - orders.estimated_delivery_at::date as days_after_promise
    from marts.fct_orders as orders
    inner join ranked_reviews as reviews
        on reviews.order_id = orders.order_id and reviews.position = 1
    where orders.is_delivered_with_dates = 1
),

bucketed as (
    select
        review_score,
        -- CASE stops at the first match, so each line only needs its upper limit.
        case
            when days_after_promise < 0 then '1. before the promised day'
            when days_after_promise = 0 then '2. on the promised day'
            when days_after_promise <= 3 then '3. 1 to 3 days late'
            when days_after_promise <= 7 then '4. 4 to 7 days late'
            else '5. more than a week late'
        end as delivery
    from delays
)

select
    delivery,
    count(*) as reviewed_orders,
    -- A window over an aggregate: SUM(COUNT(*)) adds up the groups.
    round(100.0 * count(*) / sum(count(*)) over (), 1) as percent_of_orders,
    round(avg(review_score), 2) as average_score,
    round(100.0 * count(*) filter (where review_score = 1) / count(*), 1) as percent_scored_1
from bucketed
group by delivery
order by delivery;
