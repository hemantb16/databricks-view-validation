-- Scrap rate = scrapped units / produced units, per order month, plant and product family.
-- Definition: docs/kpi_definitions.md
CREATE OR REPLACE VIEW {catalog}.qkpi_gold.kpi_scrap_rate AS
WITH produced AS (
  SELECT order_month AS month, plant, product_family, sum(quantity_produced) AS produced
  FROM {catalog}.qkpi_gold.v_production_orders
  GROUP BY order_month, plant, product_family
),
scrapped AS (
  SELECT order_month AS month, plant, product_family, sum(scrapped_quantity) AS scrapped
  FROM {catalog}.qkpi_gold.v_scrap
  GROUP BY order_month, plant, product_family
)
SELECT
  p.month, p.plant, p.product_family,
  coalesce(s.scrapped, 0) AS numerator,   -- groups without scrap keep rate 0 instead of disappearing
  p.produced AS denominator,
  coalesce(s.scrapped, 0) / p.produced AS rate
FROM produced p
LEFT JOIN scrapped s
  ON p.month = s.month AND p.plant = s.plant AND p.product_family = s.product_family;
