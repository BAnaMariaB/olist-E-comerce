-- Who gets the credit for a sale: the manager at the time, or the manager today?
-- SYNTHETIC: the managers are invented, the revenue is real.
-- Run it on the replayed database (`make replay`). In the normal build every account has one version,
-- so both columns are equal.
with sales as (
    select
        at_sale.account_manager as manager_at_sale,
        owners.account_manager as current_manager,
        items.revenue
    from {{ ref('fct_order_items') }} as items
    inner join {{ ref('dim_account') }} as at_sale using (account_version_key)
    inner join {{ ref('dim_account') }} as owners
        on at_sale.account_id = owners.account_id
            and owners.is_current = 1
),

by_sale as (
    select manager_at_sale as account_manager, sum(revenue) as revenue_at_time_of_sale
    from sales
    group by manager_at_sale
),

by_owner as (
    select current_manager as account_manager, sum(revenue) as revenue_by_current_owner
    from sales
    group by current_manager
)

select
    account_manager,
    revenue_at_time_of_sale,
    revenue_by_current_owner,
    revenue_by_current_owner - revenue_at_time_of_sale as difference
from by_sale
full join by_owner using (account_manager)
order by account_manager
