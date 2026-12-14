-- Silver: inspections (runs after production_orders).
--   R01_duplicate         another row with the same inspection_id came first -> keep the first copy
--   R02_missing_attribute result null or not one of pass/rework/fail -> cannot count towards FPY
--   R06_orphan_order      order_id not in silver.production_orders (unknown order, or the order
--                         itself was quarantined) -> no plant/family to report it under
CREATE OR REPLACE TEMPORARY VIEW stage_inspections AS
SELECT i.*,
  CASE
    WHEN row_number() OVER (PARTITION BY i.inspection_id ORDER BY i._ingested_at) > 1 THEN 'R01_duplicate'
    WHEN i.result IS NULL OR i.result NOT IN ('pass', 'rework', 'fail') THEN 'R02_missing_attribute'
    WHEN p.order_id IS NULL THEN 'R06_orphan_order'
  END AS reject_reason
FROM {catalog}.qkpi_bronze.inspections i
LEFT JOIN {catalog}.qkpi_silver.production_orders p ON i.order_id = p.order_id;

CREATE OR REPLACE TABLE {catalog}.qkpi_silver.inspections AS
SELECT inspection_id, order_id, inspection_ts, result, defect_code, inspector_shift
FROM stage_inspections WHERE reject_reason IS NULL;

INSERT INTO {catalog}.qkpi_silver.quarantine
SELECT 'inspections', inspection_id, reject_reason FROM stage_inspections WHERE reject_reason IS NOT NULL;
