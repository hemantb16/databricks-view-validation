# Views vs tables in Databricks

| | Table (managed Delta) | View |
|---|---|---|
| Stores data | yes: Parquet files plus a Delta transaction log in Unity Catalog storage | no: only the SQL text is stored |
| When the logic runs | once, when the table is written | every time someone queries the view |
| Freshness | as fresh as the last write | always reflects the current source tables |
| Cost | storage; cheap to read | no storage; compute on every read |
| Time travel / history | yes (`DESCRIBE HISTORY`, `VERSION AS OF`) | no, but the underlying tables have it |
| Permissions | granted on the table | granted on the view; readers do not need rights on the source tables, so a view can expose a subset of columns or rows |

**Why this project uses both.** Bronze and silver are tables, because they are the
stored and versioned record of what arrived and what was accepted. Everything in
`qkpi_gold` is a view: one agreed definition of each number that is always computed
from current silver data, so the KPI logic lives in one place and cannot drift out of
date. With this data size a view is fast enough. If a view became slow, the next
step would be a **materialized view** (stored and refreshed by Databricks) or a gold
table written by the scheduled job.

**Testing views.** A view can break without anyone touching it. For example, a source
column gets renamed, or bad rows in silver flow straight through. That is why the
validation suite in step 5 runs against the views on every refresh, not once at deploy
time.
