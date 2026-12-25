{{ config(tags=['synthetic']) }}

-- Active means a sale in the last 180 days of the data. An account starts before the first sale.
with data_end as (
    select max(last_sale_date) as last_day from {{ ref('dim_seller') }}
)

select accounts.account_id
from {{ ref('dim_account') }} as accounts
inner join {{ ref('dim_seller') }} as sellers using (seller_id)
cross join data_end
where accounts.is_current = 1
    and (
        accounts.is_active <> coalesce(sellers.last_sale_date > data_end.last_day - 180, false)::integer
        or accounts.onboarding_date > sellers.first_sale_date
    )
