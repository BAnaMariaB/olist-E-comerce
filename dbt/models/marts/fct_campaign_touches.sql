{{ config(tags=['synthetic']) }}

select
    touches.touch_id,
    touches.campaign_id,
    contacts.customer_unique_id,
    touches.sent_at::date as sent_date,
    touches.sent_at,
    touches.is_opened,
    touches.is_clicked,
    touches.is_converted
from {{ ref('stg_crm_campaign_touches') }} as touches
inner join {{ ref('stg_crm_contacts') }} as contacts using (contact_id)
