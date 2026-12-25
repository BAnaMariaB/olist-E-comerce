SELECT
  "marts"."fct_category_orders"."category" AS "category",
  SUM("marts"."fct_category_orders"."item_count") AS "items",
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
  ) AS "freight_ratio",
  CAST(
    SUM(
      "marts"."fct_category_orders"."high_freight_items"
    ) AS DOUBLE PRECISION
  ) / NULLIF(
    CAST(
      SUM("marts"."fct_category_orders"."item_count") AS DOUBLE PRECISION
    ),
    0.0
  ) AS "high_freight"
FROM
  "marts"."fct_category_orders"
GROUP BY
  "marts"."fct_category_orders"."category"
ORDER BY
  "items" DESC,
  "marts"."fct_category_orders"."category" ASC
LIMIT
  20
