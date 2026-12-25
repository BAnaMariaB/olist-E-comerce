{{ config(tags=['synthetic']) }}

-- `converted` must be true when, and only when, the person bought between the touch and the end date.
with bought as (
    select distinct touches.touch_id
    from {{ ref('stg_crm_campaign_touches') }} as touches
    inner join {{ ref('stg_crm_contacts') }} as contacts using (contact_id)
    inner join {{ ref('stg_crm_campaigns') }} as campaigns using (campaign_id)
    inner join {{ ref('int_orders') }} as orders using (customer_unique_id)
    where orders.is_revenue_status = 1
        and orders.purchased_at > touches.sent_at
        and orders.purchased_at < campaigns.end_date
)

select touches.touch_id
from {{ ref('stg_crm_campaign_touches') }} as touches
left join bought using (touch_id)
where touches.is_converted <> (bought.touch_id is not null)::integer
