-- 9. Which sellers active in early 2018 had stopped selling by the summer?
-- Shows: an anti-join with NOT EXISTS, conditional aggregation by size band.
--
-- NOT EXISTS rather than NOT IN: if the subquery of NOT IN returns a single NULL,
-- the whole condition is never true and the query returns no rows.
with first_quarter as (
    select
        seller_id,
        count(*) as orders,
        sum(revenue) as revenue
    from marts.fct_seller_orders
    where is_revenue_status = 1 and purchase_date between '2018-01-01' and '2018-03-31'
    group by seller_id
),

flagged as (
    select
        *,
        not exists (
            select 1
            from marts.fct_seller_orders as later
            where later.seller_id = first_quarter.seller_id
                and later.is_revenue_status = 1
                and later.purchase_date between '2018-06-01' and '2018-08-31'
        ) as has_left,
        case
            when orders < 10 then '1. under 10 orders'
            when orders < 50 then '2. 10 to 49 orders'
            else '3. 50 orders or more'
        end as size_band
    from first_quarter
)

select
    coalesce(size_band, 'all') as orders_in_first_quarter,
    count(*) as sellers,
    count(*) filter (where has_left) as sellers_who_left,
    round(100.0 * count(*) filter (where has_left) / count(*), 1) as percent_who_left,
    round(coalesce(sum(revenue) filter (where has_left), 0)) as their_first_quarter_revenue,
    round(100 * coalesce(sum(revenue) filter (where has_left), 0) / sum(revenue), 1) as percent_of_band_revenue
from flagged
-- ROLLUP adds the total row, where size_band is NULL.
group by rollup (size_band)
order by size_band nulls last;
