-- Silver: customer_complaints.
--   R01_duplicate         another row with the same complaint_id came first
--   R02_missing_attribute product_family is null -> complaint rate is per product family
CREATE OR REPLACE TEMPORARY VIEW stage_customer_complaints AS
SELECT *,
  CASE
    WHEN row_number() OVER (PARTITION BY complaint_id ORDER BY _ingested_at) > 1 THEN 'R01_duplicate'
    WHEN product_family IS NULL THEN 'R02_missing_attribute'
  END AS reject_reason
FROM {catalog}.qkpi_bronze.customer_complaints;

CREATE OR REPLACE TABLE {catalog}.qkpi_silver.customer_complaints AS
SELECT complaint_id, product_family, complaint_date, description, true_category
FROM stage_customer_complaints WHERE reject_reason IS NULL;

INSERT INTO {catalog}.qkpi_silver.quarantine
SELECT 'customer_complaints', complaint_id, reject_reason
FROM stage_customer_complaints WHERE reject_reason IS NOT NULL;

-- How many rows each rule removed, per table (read by the docs and the README).
CREATE OR REPLACE VIEW {catalog}.qkpi_quality.cleaning_log AS
SELECT source_table, reject_reason, count(*) AS rows_quarantined
FROM {catalog}.qkpi_silver.quarantine
GROUP BY source_table, reject_reason;
