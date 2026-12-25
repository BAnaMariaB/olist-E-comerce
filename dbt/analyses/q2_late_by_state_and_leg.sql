-- Question 2: which states drive late deliveries, and on which leg?
-- excess_late: late orders above what the state would have at the national rate.
with states as (
    select
        delivery_state,
        sum(is_delivered_with_dates) as delivered,
        sum(is_late) as late,
        avg(seller_leg_days) filter (where is_late = 1) as seller_leg_late,
        avg(seller_leg_days) filter (where is_late = 0 and is_delivered_with_dates = 1) as seller_leg_on_time,
        avg(carrier_leg_days) filter (where is_late = 1) as carrier_leg_late,
        avg(carrier_leg_days) filter (where is_late = 0 and is_delivered_with_dates = 1) as carrier_leg_on_time
    from {{ ref('fct_orders') }}
    group by rollup (delivery_state)
),

national as (
    select late::numeric / delivered as late_rate, late from states
    where delivery_state is null
)

select
    coalesce(states.delivery_state, 'All of Brazil') as delivery_state,
    states.delivered,
    states.late,
    round(100.0 * states.late / states.delivered, 1) as late_percent,
    round(100.0 * states.late / national.late, 1) as percent_of_all_late,
    round(states.late - states.delivered * national.late_rate) as excess_late,
    round(states.seller_leg_late - states.seller_leg_on_time, 1) as extra_seller_days_when_late,
    round(states.carrier_leg_late - states.carrier_leg_on_time, 1) as extra_carrier_days_when_late
from states
cross join national
order by states.delivery_state is not null, excess_late desc
