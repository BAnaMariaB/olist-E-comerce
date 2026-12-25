{{ config(tags=['synthetic']) }}

-- Type 2: one row per version of a seller account. A version is valid from the start of `valid_from`
-- until just before `valid_to`. Add `is_current = 1` to get one row per seller.
with versions as (
    select
        *,
        -- The first version starts with the account, even if the first extract came after a change.
        case
            when row_number() over (partition by account_id order by dbt_valid_from) = 1 then onboarding_date
            else dbt_valid_from
        end as valid_from
    from {{ ref('crm_accounts_history') }}
)

select
    versions.account_id || '-' || versions.valid_from as account_version_key,
    versions.account_id,
    versions.seller_id,
    left(versions.seller_id, 8) as seller_code,
    sellers.state as seller_state,
    versions.tier,
    versions.account_manager,
    versions.status,
    (versions.status = 'active')::integer as is_active,
    versions.onboarding_date,
    versions.valid_from,
    versions.dbt_valid_to as valid_to,
    (versions.dbt_valid_to is null)::integer as is_current
from versions
inner join {{ ref('dim_seller') }} as sellers using (seller_id)
