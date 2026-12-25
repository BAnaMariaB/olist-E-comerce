{{ config(tags=['synthetic']) }}

-- A ticket opens after the purchase, closes after it opens, and belongs to the person who ordered.
select tickets.ticket_id
from {{ ref('stg_crm_support_tickets') }} as tickets
inner join {{ ref('int_orders') }} as orders using (order_id)
inner join {{ ref('stg_crm_contacts') }} as contacts using (contact_id)
where tickets.opened_at <= orders.purchased_at
    or tickets.closed_at <= tickets.opened_at
    or contacts.customer_unique_id <> orders.customer_unique_id
    or (tickets.resolution_status = 'open') <> (tickets.closed_at is null)
