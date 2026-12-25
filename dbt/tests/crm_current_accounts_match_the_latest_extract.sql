{{ config(tags=['synthetic']) }}

-- The snapshot only looks at `updated_at`. If an account changes without a later date, the change is missed:
-- this test finds it. After a change to crm/generate.py, `make reset` and a new build start the history again.
select
    extract.account_id,
    extract.updated_at,
    versions.valid_from
from {{ ref('stg_crm_accounts') }} as extract
left join {{ ref('dim_account') }} as versions
    on extract.account_id = versions.account_id
        and versions.is_current = 1
where (extract.tier, extract.account_manager, extract.status, extract.onboarding_date)
    is distinct from (versions.tier, versions.account_manager, versions.status, versions.onboarding_date)
