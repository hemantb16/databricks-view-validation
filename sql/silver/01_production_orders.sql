-- Silver: production_orders. Each bronze row gets the FIRST rule it breaks as reject_reason;
-- rows with no reason go to silver, the others to qkpi_silver.quarantine (nothing is silently dropped).
--   R01_duplicate         another row with the same order_id came first -> keep only the first copy
--   R02_missing_attribute plant is null -> KPIs are reported per plant, row cannot be attributed
--   R03_non_positive_qty  quantity_produced <= 0 -> physically impossible, would distort every rate
--   R04_dates_out_of_order end_ts < start_ts -> timestamps unreliable, order month is ambiguous
CREATE OR REPLACE TEMPORARY VIEW stage_production_orders AS
SELECT *,
  CASE
    WHEN row_number() OVER (PARTITION BY order_id ORDER BY _ingested_at) > 1 THEN 'R01_duplicate'
    WHEN plant IS NULL OR line IS NULL OR product_family IS NULL THEN 'R02_missing_attribute'
    WHEN quantity_produced <= 0 THEN 'R03_non_positive_qty'
    WHEN end_ts < start_ts THEN 'R04_dates_out_of_order'
  END AS reject_reason
FROM {catalog}.qkpi_bronze.production_orders;

CREATE OR REPLACE TABLE {catalog}.qkpi_silver.production_orders AS
SELECT order_id, plant, line, product_family, quantity_produced, start_ts, end_ts
FROM stage_production_orders WHERE reject_reason IS NULL;

CREATE OR REPLACE TABLE {catalog}.qkpi_silver.quarantine AS
SELECT 'production_orders' AS source_table, order_id AS record_key, reject_reason
FROM stage_production_orders WHERE reject_reason IS NOT NULL;
