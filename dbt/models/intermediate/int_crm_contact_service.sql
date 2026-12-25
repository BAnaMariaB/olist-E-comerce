{{ config(tags=['synthetic']) }}

-- One row per contact: open support tickets, and whether any of the person's orders was scored 1 or 2.
with tickets as (
    select contact_id, count(*) as open_ticket_count
    from {{ ref('stg_crm_support_tickets') }}
    where closed_at is null
    group by contact_id
),

low_reviews as (
    select distinct orders.customer_unique_id
    from {{ ref('int_orders') }} as orders
    inner join {{ ref('int_order_latest_review') }} as reviews using (order_id)
    where reviews.review_score <= 2
)

select
    contacts.*,
    coalesce(tickets.open_ticket_count, 0) as open_ticket_count,
    (low_reviews.customer_unique_id is not null)::integer as has_low_review
from {{ ref('stg_crm_contacts') }} as contacts
left join tickets using (contact_id)
left join low_reviews using (customer_unique_id)
