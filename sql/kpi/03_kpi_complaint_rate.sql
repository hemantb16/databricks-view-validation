-- Complaint rate = complaints received / units produced, per month and product family.
-- Complaints carry no plant. Definition: docs/kpi_definitions.md
CREATE OR REPLACE VIEW {catalog}.qkpi_gold.kpi_complaint_rate AS
WITH produced AS (
  SELECT order_month AS month, product_family, sum(quantity_produced) AS produced
  FROM {catalog}.qkpi_gold.v_production_orders
  GROUP BY order_month, product_family
),
complaints AS (
  SELECT complaint_month AS month, product_family, count(*) AS complaints
  FROM {catalog}.qkpi_gold.v_customer_complaints
  GROUP BY complaint_month, product_family
)
SELECT
  p.month, p.product_family,
  coalesce(c.complaints, 0) AS numerator,
  p.produced AS denominator,
  coalesce(c.complaints, 0) / p.produced AS rate
FROM produced p
LEFT JOIN complaints c ON p.month = c.month AND p.product_family = c.product_family;
