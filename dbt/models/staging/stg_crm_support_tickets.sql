{{ config(tags=['synthetic']) }}

select
    ticket_id,
    order_id,
    contact_id,
    category,
    opened_at::timestamp as opened_at,
    closed_at::timestamp as closed_at,
    sla_hours::integer as sla_hours,
    resolution_status
from ({{ latest_version('crm_support_tickets', ['ticket_id'], 'crm') }}) as latest
