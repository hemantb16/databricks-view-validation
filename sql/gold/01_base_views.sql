-- Base views for consumers: silver data plus the attributes every report needs
-- (plant, product family, month). No KPI logic here; the KPI views are in sql/kpi/.

CREATE OR REPLACE VIEW {catalog}.qkpi_gold.v_production_orders AS
SELECT
  order_id, plant, line, product_family, quantity_produced, start_ts, end_ts,
  CAST(date_trunc('MONTH', start_ts) AS DATE) AS order_month
FROM {catalog}.qkpi_silver.production_orders;

CREATE OR REPLACE VIEW {catalog}.qkpi_gold.v_inspections AS
SELECT
  i.inspection_id, i.order_id, i.inspection_ts, i.result, i.defect_code, i.inspector_shift,
  o.plant, o.line, o.product_family, o.order_month
FROM {catalog}.qkpi_silver.inspections i
JOIN {catalog}.qkpi_gold.v_production_orders o ON i.order_id = o.order_id;

CREATE OR REPLACE VIEW {catalog}.qkpi_gold.v_scrap AS
SELECT
  s.scrap_id, s.order_id, s.scrapped_quantity, s.reason_code,
  o.plant, o.line, o.product_family, o.order_month, o.quantity_produced
FROM {catalog}.qkpi_silver.scrap s
JOIN {catalog}.qkpi_gold.v_production_orders o ON s.order_id = o.order_id;

-- true_category is the generator's answer key; it stays in silver for the AI evaluation only.
CREATE OR REPLACE VIEW {catalog}.qkpi_gold.v_customer_complaints AS
SELECT
  complaint_id, product_family, complaint_date, description,
  CAST(date_trunc('MONTH', complaint_date) AS DATE) AS complaint_month
FROM {catalog}.qkpi_silver.customer_complaints;
