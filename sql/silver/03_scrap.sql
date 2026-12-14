-- Silver: scrap (runs after production_orders).
--   R01_duplicate         another row with the same scrap_id came first
--   R03_non_positive_qty  scrapped_quantity <= 0
--   R06_orphan_order      order_id not in silver.production_orders
--   R07_scrap_exceeds_order a single booking scraps more than the whole order produced
CREATE OR REPLACE TEMPORARY VIEW stage_scrap AS
SELECT s.*,
  CASE
    WHEN row_number() OVER (PARTITION BY s.scrap_id ORDER BY s._ingested_at) > 1 THEN 'R01_duplicate'
    WHEN s.scrapped_quantity <= 0 THEN 'R03_non_positive_qty'
    WHEN p.order_id IS NULL THEN 'R06_orphan_order'
    WHEN s.scrapped_quantity > p.quantity_produced THEN 'R07_scrap_exceeds_order'
  END AS reject_reason
FROM {catalog}.qkpi_bronze.scrap s
LEFT JOIN {catalog}.qkpi_silver.production_orders p ON s.order_id = p.order_id;

CREATE OR REPLACE TABLE {catalog}.qkpi_silver.scrap AS
SELECT scrap_id, order_id, scrapped_quantity, reason_code
FROM stage_scrap WHERE reject_reason IS NULL;

INSERT INTO {catalog}.qkpi_silver.quarantine
SELECT 'scrap', scrap_id, reject_reason FROM stage_scrap WHERE reject_reason IS NOT NULL;
