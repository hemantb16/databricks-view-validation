-- First pass yield = orders whose first inspection passed / orders inspected,
-- per order month, plant and product family. Definition: docs/kpi_definitions.md
CREATE OR REPLACE VIEW {catalog}.qkpi_gold.kpi_first_pass_yield AS
WITH first_inspection AS (
  SELECT order_month, plant, product_family, result,
         row_number() OVER (PARTITION BY order_id ORDER BY inspection_ts, inspection_id) AS attempt
  FROM {catalog}.qkpi_gold.v_inspections
)
SELECT
  order_month AS month, plant, product_family,
  sum(CASE WHEN result = 'pass' THEN 1 ELSE 0 END) AS numerator,
  count(*) AS denominator,                -- one row per inspected order after the attempt = 1 filter
  sum(CASE WHEN result = 'pass' THEN 1 ELSE 0 END) / count(*) AS rate
FROM first_inspection
WHERE attempt = 1
GROUP BY order_month, plant, product_family;
