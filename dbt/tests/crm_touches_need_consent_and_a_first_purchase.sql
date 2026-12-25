{{ config(tags=['synthetic']) }}

-- Only contacts who accept marketing, only after their first purchase, only while the campaign runs.
select touches.touch_id
from {{ ref('stg_crm_campaign_touches') }} as touches
inner join {{ ref('stg_crm_contacts') }} as contacts using (contact_id)
inner join {{ ref('stg_crm_campaigns') }} as campaigns using (campaign_id)
left join (
    select customer_unique_id, min(purchased_at) as first_purchase_at
    from {{ ref('int_orders') }}
    where is_revenue_status = 1
    group by customer_unique_id
) as firsts using (customer_unique_id)
where contacts.has_marketing_consent = 0
    or firsts.first_purchase_at is null
    or touches.sent_at <= firsts.first_purchase_at
    or touches.sent_at < campaigns.start_date
    or touches.sent_at >= campaigns.end_date
