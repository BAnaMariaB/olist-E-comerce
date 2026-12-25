SELECT
  "marts"."fct_category_orders"."delivery_state" AS "delivery_state",
  CAST(
    SUM(
      "marts"."fct_category_orders"."freight_ratio_total"
    ) AS DOUBLE PRECISION
  ) / NULLIF(
    CAST(
      SUM(
        "marts"."fct_category_orders"."priced_item_count"
      ) AS DOUBLE PRECISION
    ),
    0.0
  ) AS "freight_ratio"
FROM
  "marts"."fct_category_orders"
GROUP BY
  "marts"."fct_category_orders"."delivery_state"
ORDER BY
  "freight_ratio" DESC,
  "marts"."fct_category_orders"."delivery_state" ASC
