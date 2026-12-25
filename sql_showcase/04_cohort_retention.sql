-- 4. Of the customers who first bought in a given month, how many buy again in later months?
-- Shows: a cohort table, COUNT(DISTINCT) with FILTER to pivot, unfinished periods left empty.
--
-- Recent cohorts have not had time to come back. Showing 0 for them would look like a collapse
-- in loyalty, so a month that is not over in the data is NULL, not 0.
-- A second order in the same month as the first is month 0 and is not shown.
with purchases as (
    select
        customer_unique_id,
        date_trunc('month', purchase_date)::date as purchase_month,
        -- customer_unique_id is the person; Olist gives a new customer_id to every order.
        date_trunc('month', min(purchase_date) over (partition by customer_unique_id))::date as cohort_month
    from marts.fct_orders
    where is_revenue_status = 1
),

aged as (
    select
        customer_unique_id,
        cohort_month,
        (extract(year from purchase_month) - extract(year from cohort_month)) * 12
        + extract(month from purchase_month) - extract(month from cohort_month) as month_number
    from purchases
),

cohorts as (
    select
        cohort_month,
        count(distinct customer_unique_id) as customers,
        count(distinct customer_unique_id) filter (where month_number = 1) as month_1,
        count(distinct customer_unique_id) filter (where month_number = 2) as month_2,
        count(distinct customer_unique_id) filter (where month_number = 3) as month_3,
        count(distinct customer_unique_id) filter (where month_number between 1 and 6) as months_1_to_6
    from aged
    where cohort_month between '2017-01-01' and '2018-08-01'
    group by cohort_month
)

-- August 2018 is the last complete month.
select
    to_char(cohort_month, 'YYYY-MM') as first_purchase,
    customers,
    case when cohort_month <= date '2018-07-01' then round(100.0 * month_1 / customers, 2) end as percent_month_1,
    case when cohort_month <= date '2018-06-01' then round(100.0 * month_2 / customers, 2) end as percent_month_2,
    case when cohort_month <= date '2018-05-01' then round(100.0 * month_3 / customers, 2) end as percent_month_3,
    case
        when cohort_month <= date '2018-02-01'
            then round(100.0 * months_1_to_6 / customers, 2)
    end as percent_months_1_to_6
from cohorts
order by cohort_month;
