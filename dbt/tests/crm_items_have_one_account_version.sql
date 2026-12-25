{{ config(tags=['synthetic']) }}

-- Exactly one version covers each purchase, and it is the one stored on the item.
select
    items.order_item_key,
    count(accounts.account_version_key) as versions_found
from {{ ref('fct_order_items') }} as items
inner join {{ ref('int_orders') }} as orders using (order_id)
left join {{ ref('dim_account') }} as accounts
    on items.seller_id = accounts.seller_id
        and accounts.valid_from <= orders.purchased_at
        and (accounts.valid_to is null or accounts.valid_to > orders.purchased_at)
group by items.order_item_key, items.account_version_key
having count(accounts.account_version_key) <> 1
    or max(accounts.account_version_key) is distinct from items.account_version_key
