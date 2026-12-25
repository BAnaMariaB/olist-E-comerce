-- One row per seller with at least one counted order, over the whole period.
with totals as (
    select
        seller_id,
        sum(is_revenue_status) as order_count,
        sum(revenue) as revenue,
        sum(revenue_at_risk) as revenue_at_risk,
        avg(review_score) as average_review_score,
        sum(has_review) as review_count,
        sum(is_late)::numeric / nullif(sum(is_delivered_with_dates), 0) as late_delivery_rate,
        sum(is_handover_late)::numeric / nullif(sum(has_handover_dates), 0) as late_handover_rate,
        max(purchase_date) filter (where is_revenue_status = 1) as last_sale_date
    from {{ ref('fct_seller_orders') }}
    group by seller_id
    having sum(is_revenue_status) > 0
),

compared as (
    select
        *,
        revenue_at_risk / nullif(revenue, 0) as at_risk_share,
        sum(revenue_at_risk) over () / sum(revenue) over () as marketplace_at_risk_share,
        (order_count >= 30)::integer as is_rankable,
        (last_sale_date > max(last_sale_date) over () - 180)::integer as is_active
    from totals
),

measured as (
    select
        *,
        -- What would stop being at risk if the seller did as well as the marketplace as a whole.
        greatest(revenue_at_risk - revenue * marketplace_at_risk_share, 0)::numeric(12, 2) as recoverable_revenue
    from compared
),

ranked as (
    select
        *,
        case
            when is_rankable = 1 and is_active = 1
                then row_number() over (
                        partition by is_rankable, is_active
                        order by recoverable_revenue desc, seller_id asc
                    )
        end as priority_rank
    from measured
)

select
    ranked.seller_id,
    left(ranked.seller_id, 8) as seller_code,
    sellers.city as seller_city,
    sellers.state as seller_state,
    ranked.order_count,
    ranked.revenue,
    ranked.revenue_at_risk,
    ranked.at_risk_share,
    ranked.marketplace_at_risk_share,
    ranked.recoverable_revenue,
    ranked.average_review_score,
    ranked.review_count,
    ranked.late_delivery_rate,
    ranked.late_handover_rate,
    ranked.last_sale_date,
    ranked.is_rankable,
    ranked.is_active,
    ranked.priority_rank,
    (ranked.priority_rank is not null)::integer as is_ranked,
    (coalesce(ranked.priority_rank, 21) <= 20)::integer as is_top_20,
    case when ranked.priority_rank <= 20 then ranked.recoverable_revenue else 0 end as top_20_recoverable_revenue
from ranked
inner join {{ ref('dim_seller') }} as sellers using (seller_id)
