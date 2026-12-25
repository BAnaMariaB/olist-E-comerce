-- 1. Do customers pay what the items cost?
-- Shows: CTEs, aggregating before a join, the fan-out trap.
--
-- An order can have several items AND several payments. Joining the two tables directly gives
-- items x payments rows per order, so both sums come out too high. No error is raised.
-- The "direct join" row is the mistake, kept here to show its size.
with counted_orders as (
    select order_id
    from marts.fct_orders
    where is_revenue_status = 1
),

-- One row per order on each side, so the join below cannot multiply anything.
item_totals as (
    select order_id, sum(price + freight_value) as items_total
    from staging.stg_order_items
    group by order_id
),

payment_totals as (
    select order_id, sum(payment_value) as payments_total
    from staging.stg_order_payments
    group by order_id
),

direct_join as (
    select
        sum(items.price + items.freight_value) as items_total,
        sum(payments.payment_value) as payments_total
    from counted_orders
    inner join staging.stg_order_items as items using (order_id)
    inner join staging.stg_order_payments as payments using (order_id)
),

-- Left joins: an order without items or without payments must stay visible.
summed_first as (
    select
        sum(item_totals.items_total) as items_total,
        sum(payment_totals.payments_total) as payments_total
    from counted_orders
    left join item_totals using (order_id)
    left join payment_totals using (order_id)
)

select 'direct join (wrong)' as method, items_total, payments_total from direct_join
union all
select 'summed per order first', items_total, payments_total from summed_first;
