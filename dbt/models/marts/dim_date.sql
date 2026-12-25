{{ config(grants={'+select': ['marts_regional']}) }}

select
    day::date as date_day,
    extract(year from day)::integer as year,
    extract(quarter from day)::integer as quarter,
    extract(month from day)::integer as month,
    to_char(day, 'YYYY-MM') as year_month,
    date_trunc('month', day)::date as month_start,
    date_trunc('week', day)::date as week_start,
    extract(isodow from day)::integer as day_of_week,
    (extract(isodow from day) >= 6)::integer as is_weekend,
    -- The months outside this range hold too few orders to compare.
    (day between date '2017-01-01' and date '2018-08-31')::integer as is_trend_period
from generate_series(timestamp '2016-01-01', timestamp '2018-12-31', interval '1 day') as day
