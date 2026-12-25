{{ config(grants={'+select': ['marts_regional']}, post_hook="{{ restrict_to_region('state') }}") }}

-- The contact columns at the end are SYNTHETIC: a CRM contact and a customer are the same person.
-- Every person who placed an order, including those whose orders were all canceled.
with latest_location as (
    select distinct on (customer_unique_id)
        customer_unique_id,
        delivery_zip_code_prefix as zip_code_prefix,
        delivery_city as city,
        delivery_state as state
    from {{ ref('int_orders') }}
    order by customer_unique_id asc, purchased_at desc, order_id asc
)

select
    location.customer_unique_id,
    location.zip_code_prefix,
    location.city,
    location.state,
    purchases.first_purchase_date,
    purchases.last_purchase_date,
    coalesce(purchases.purchase_count, 0) as purchase_count,
    coalesce(purchases.revenue, 0) as revenue,
    (purchases.purchase_count is not null)::integer as has_purchased,
    (coalesce(purchases.purchase_count, 0) >= 2)::integer as is_repeat,
    purchases.recency_days,
    purchases.recency_score,
    purchases.monetary_score,
    coalesce(purchases.rfm_segment, 'no counted purchase') as rfm_segment,

    contacts.contact_id,
    contacts.acquisition_channel,
    contacts.has_marketing_consent,
    contacts.lifecycle_stage,
    contacts.open_ticket_count,
    contacts.has_low_review,
    -- Has bought, but not in the last 180 days, and has a reason to be unhappy.
    (
        coalesce(purchases.recency_days, 0) >= 180
        and (contacts.has_low_review = 1 or contacts.open_ticket_count > 0)
    )::integer as is_at_risk_customer
from latest_location as location
left join {{ ref('int_customer_purchases') }} as purchases using (customer_unique_id)
left join {{ ref('int_crm_contact_service') }} as contacts using (customer_unique_id)
