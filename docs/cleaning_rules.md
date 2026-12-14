# Silver cleaning rules

Bronze keeps every row exactly as the source delivered it. Silver applies the rules
below. A row that breaks a rule is **not deleted**: it is written to
`qkpi_silver.quarantine` with the rule id, so every removed row can be explained and
traced back to bronze. Only the first rule a row breaks is recorded (rules are checked
in the order listed). Row counts per rule come from `qkpi_quality.cleaning_log`; the
latest numbers are in the README.

| Rule | Applies to | Condition | Why |
|---|---|---|---|
| R01_duplicate | all four tables | a row with the same business key was already seen | duplicates would double-count produced, scrapped and complained quantities; the first copy is kept |
| R02_missing_attribute | production_orders | plant, line or product_family is null | every KPI is reported by plant and product family |
| R02_missing_attribute | inspections | result is null or not pass / rework / fail | the result is what first pass yield is built from |
| R02_missing_attribute | customer_complaints | product_family is null | the complaint rate is per product family |
| R03_non_positive_qty | production_orders, scrap | quantity ≤ 0 | a negative quantity is physically impossible and flips the sign of a rate |
| R04_dates_out_of_order | production_orders | end_ts < start_ts | the order's month and duration become unreliable |
| R06_orphan_order | inspections, scrap | order_id not in silver.production_orders | the row cannot be attributed to a plant or product family |
| R07_scrap_exceeds_order | scrap | a single booking scraps more than the order produced | would push the scrap rate above 100 % |

## Things worth knowing

- **Cascade.** R06 also catches inspections and scrap whose order *exists* in bronze but
  was quarantined by R02–R04. That is why R06 counts are higher than the number of
  orphan keys planted by the generator: the extra rows belong to rejected orders.
- **Rule numbers are stable.** R05 is unused on purpose (it was a separate
  "invalid result value" rule, merged into R02), so the ids keep their meaning.
- **Quarantine instead of fixing.** No value is guessed or repaired (e.g. swapping
  dates or flipping signs). In a real plant the fix belongs in the source system;
  silver only guarantees that what it contains is trustworthy.

The SQL is in `sql/silver/`, one file per table, with the same rule ids in comments.
