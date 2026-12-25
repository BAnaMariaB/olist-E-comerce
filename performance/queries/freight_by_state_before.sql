SELECT
  "marts"."fct_order_items"."delivery_state" AS "delivery_state",
  AVG("marts"."fct_order_items"."freight_ratio") AS "freight_ratio"
FROM
  "marts"."fct_order_items"
GROUP BY
  "marts"."fct_order_items"."delivery_state"
ORDER BY
  "freight_ratio" DESC,
  "marts"."fct_order_items"."delivery_state" ASC
