{{ config(tags=['synthetic']) }}

select
    touch_id,
    campaign_id,
    contact_id,
    sent_at::timestamp as sent_at,
    opened::boolean::integer as is_opened,
    clicked::boolean::integer as is_clicked,
    converted::boolean::integer as is_converted
from ({{ latest_version('crm_campaign_touches', ['touch_id'], 'crm') }}) as latest
