{{ config(tags=['synthetic']) }}

select
    contact_id,
    customer_unique_id,
    acquisition_channel,
    consent_marketing::boolean::integer as has_marketing_consent,
    lifecycle_stage
from ({{ latest_version('crm_contacts', ['contact_id'], 'crm') }}) as latest
