{{ config(tags=['synthetic']) }}

-- Each version ends where the next one starts, only the last one is current, and the first covers the first sale.
with ordered as (
    select
        *,
        lead(valid_from) over versions as next_from,
        row_number() over versions as version_number
    from {{ ref('dim_account') }}
    window versions as (partition by account_id order by valid_from, valid_to)
)

select
    ordered.account_id,
    ordered.valid_from,
    ordered.valid_to,
    ordered.next_from
from ordered
inner join {{ ref('dim_seller') }} as sellers using (seller_id)
where ordered.valid_to is distinct from ordered.next_from
    or ordered.valid_to <= ordered.valid_from
    or ordered.is_current <> (ordered.next_from is null)::integer
    or (ordered.version_number = 1 and ordered.valid_from > sellers.first_sale_date)
