SELECT
  CAST(
    DATE_TRUNC('month', "marts"."fct_orders"."purchase_date") AS date
  ) AS "purchase_date",
  SUM("marts"."fct_orders"."revenue") AS "revenue"
FROM
  "marts"."fct_orders"
  LEFT JOIN (
    SELECT
      "marts"."dim_date"."date_day" AS "date_day",
      "marts"."dim_date"."year" AS "year",
      "marts"."dim_date"."quarter" AS "quarter",
      "marts"."dim_date"."month" AS "month",
      "marts"."dim_date"."year_month" AS "year_month",
      "marts"."dim_date"."month_start" AS "month_start",
      "marts"."dim_date"."week_start" AS "week_start",
      "marts"."dim_date"."day_of_week" AS "day_of_week",
      "marts"."dim_date"."is_weekend" AS "is_weekend",
      "marts"."dim_date"."is_trend_period" AS "is_trend_period"
    FROM
      "marts"."dim_date"
  ) AS "dim_date__via__purchase_date" ON "marts"."fct_orders"."purchase_date" = "dim_date__via__purchase_date"."date_day"
WHERE
  "dim_date__via__purchase_date"."is_trend_period" = 1
GROUP BY
  CAST(
    DATE_TRUNC('month', "marts"."fct_orders"."purchase_date") AS date
  )
ORDER BY
  CAST(
    DATE_TRUNC('month', "marts"."fct_orders"."purchase_date") AS date
  ) ASC
