-- Question 10 (SYNTHETIC DATA, method demonstration): do late support answers go with fewer repeat purchases?
-- Every ticket is followed for the same 180 days after its deadline. The last row is the difference.
with groups as (
    select
        sla_outcome,
        count(*) as tickets,
        sum(has_bought_again) as came_back,
        avg(has_bought_again) as return_rate
    from {{ ref('fct_support_tickets') }}
    where is_followed_180_days = 1
    group by sla_outcome
),

difference as (
    select
        late.return_rate - in_time.return_rate as gap,
        1.96 * sqrt(
            late.return_rate * (1 - late.return_rate) / late.tickets
            + in_time.return_rate * (1 - in_time.return_rate) / in_time.tickets
        ) as margin
    from groups as late
    inner join groups as in_time on late.sla_outcome = 'closed late' and in_time.sla_outcome = 'closed in time'
)

select
    sla_outcome,
    tickets,
    came_back,
    round(100 * return_rate, 2) as return_pct,
    round((100 * 1.96 * sqrt(return_rate * (1 - return_rate) / tickets))::numeric, 2) as margin_points
from groups
union all
select 'difference', null, null, round(100 * gap, 2), round((100 * margin)::numeric, 2)
from difference
