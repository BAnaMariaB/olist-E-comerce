{{ config(tags=['synthetic'], grants={'+select': ['marts_regional']}, post_hook="{{ restrict_to_region('delivery_state') }}") }}

with data_end as (
    select max(purchased_at) as ended_at
    from {{ ref('int_orders') }}
    where is_revenue_status = 1
),

timed as (
    select
        tickets.*,
        orders.customer_unique_id,
        orders.delivery_state,
        data_end.ended_at,
        tickets.opened_at + tickets.sla_hours * interval '1 hour' as sla_deadline_at
    from {{ ref('stg_crm_support_tickets') }} as tickets
    inner join {{ ref('int_orders') }} as orders using (order_id)
    cross join data_end
),

flagged as (
    select
        *,
        (closed_at is not null)::integer as is_closed,
        (closed_at is not null and closed_at > sla_deadline_at)::integer as is_sla_breached,
        (closed_at is null and ended_at > sla_deadline_at)::integer as is_open_past_deadline,
        -- Every ticket compared on repeat purchases must have been followed for the same 180 days.
        (closed_at is not null and sla_deadline_at + interval '180 days' <= ended_at)::integer as is_followed_180_days
    from timed
),

-- Counted from the deadline, the moment from which a ticket is known to be late or not.
returned as (
    select distinct flagged.ticket_id
    from flagged
    inner join {{ ref('int_orders') }} as later using (customer_unique_id)
    where later.is_revenue_status = 1
        and later.purchased_at > flagged.sla_deadline_at
        and later.purchased_at <= flagged.sla_deadline_at + interval '180 days'
)

select
    ticket_id,
    order_id,
    customer_unique_id,
    opened_at::date as opened_date,
    delivery_state,
    category,
    resolution_status,
    opened_at,
    closed_at,
    sla_hours,
    sla_deadline_at,
    (extract(epoch from closed_at - opened_at) / 3600)::numeric(10, 2) as hours_to_close,
    is_closed,
    is_sla_breached,
    is_open_past_deadline,
    case
        when is_closed = 0 then 'still open'
        when is_sla_breached = 1 then 'closed late'
        else 'closed in time'
    end as sla_outcome,
    is_followed_180_days,
    (is_followed_180_days = 1 and returned.ticket_id is not null)::integer as has_bought_again
from flagged
left join returned using (ticket_id)
