SELECT
  "dim_product__via__product_id"."category" AS "dim_product__via__product_id__category",
  COUNT(*) AS "items",
  AVG("marts"."fct_order_items"."freight_ratio") AS "freight_ratio",
  CAST(
    SUM("marts"."fct_order_items"."is_high_freight") AS DOUBLE PRECISION
  ) / NULLIF(CAST(COUNT(*) AS DOUBLE PRECISION), 0.0) AS "high_freight"
FROM
  "marts"."fct_order_items"
  LEFT JOIN (
    SELECT
      "marts"."dim_product"."product_id" AS "product_id",
      "marts"."dim_product"."category_portuguese" AS "category_portuguese",
      "marts"."dim_product"."category" AS "category",
      "marts"."dim_product"."product_photos_count" AS "product_photos_count",
      "marts"."dim_product"."product_description_length" AS "product_description_length",
      "marts"."dim_product"."product_weight_g" AS "product_weight_g",
      "marts"."dim_product"."product_length_cm" AS "product_length_cm",
      "marts"."dim_product"."product_height_cm" AS "product_height_cm",
      "marts"."dim_product"."product_width_cm" AS "product_width_cm"
    FROM
      "marts"."dim_product"
  ) AS "dim_product__via__product_id" ON "marts"."fct_order_items"."product_id" = "dim_product__via__product_id"."product_id"
GROUP BY
  "dim_product__via__product_id"."category"
ORDER BY
  "items" DESC,
  "dim_product__via__product_id"."category" ASC
LIMIT
  20
