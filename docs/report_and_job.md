# Monthly Q-KPI report and scheduled refresh

## The report

`notebooks/07_qkpi_report` is the report: three small-multiple line charts (scrap rate
and FPY by plant, complaint rate by product family) and the monthly tables behind
them, also saved as `results/qkpi_monthly_*.csv`. Complaint rate has no plant split
because complaints carry no plant in the source.

**As an AI/BI dashboard (optional, Free Edition UI).** *New → Dashboard → Data →
Create from SQL*. Add one dataset per KPI, for example:

```sql
SELECT month, plant, sum(numerator) / sum(denominator) AS scrap_rate
FROM workspace.qkpi_gold.kpi_scrap_rate
GROUP BY month, plant
```

Then add a line chart per dataset (x = month, y = rate, color = plant or family) and
a filter on `product_family`. Dashboards are not listed as a Free Edition
limitation, but the docs do not confirm them either; the notebook report works
either way. Export the dashboard as `.lvdash.json` into the Git folder to version it.

## The job

**Status:** created in Free Edition on 2026-12-14 as `qkpi_refresh`, scheduled monthly
(1st of the month, 06:00 Europe/Berlin). The first run, started manually, succeeded:
all five tasks succeeded, 5 min 47 s in total (`docs/img/screenshots/6_job_run.png` for the run, `7_job_tasks.png` for each task). Task times: silver 2 min 58 s, views 13 s, validate 1 min 32 s, export 32 s, report 27 s. Free Edition
accepted the schedule. The schedule is currently **paused**; resume it with ▶ under
*Schedules & Triggers*.

Free Edition allows Jobs (limit: 5 concurrent job tasks per account). This job runs
its tasks one after another, so only one task runs at a time.

*Jobs & Pipelines → Create → Job*, name `qkpi_refresh`, then add notebook tasks, each
depending on the previous one, with the parameter `catalog = workspace`:

| Task | Notebook | Why |
|---|---|---|
| silver | `notebooks/02_silver` | rebuild cleaned tables from bronze |
| views | `notebooks/03_views` | recreate views (picks up SQL changes) |
| validate | `notebooks/04_validate` | run all tests; **fails the job if a gold test fails** |
| export | `notebooks/05_export_results` | CSVs and view docs |
| report | `notebooks/07_qkpi_report` | monthly tables and chart |

Compute: *Serverless* (the only option in Free Edition). Source: *Workspace*, pointing
at the notebooks in your Git folder, or *Git provider* to run straight from the
GitHub branch.

**Schedule:** *Add trigger → Scheduled*, cron `0 0 6 1 * ?` (Quartz syntax:
06:00 on the 1st of every month), time zone Europe/Berlin. Add an email
notification on failure to yourself.

Because validate stops the job, a broken view never reaches the report: the export and
report tasks only run when every gold test passed.

**If scheduling is refused** (for example after hitting the daily quota), run the job
manually with *Run now*; the task chain is the same. The generator
(`01_generate_bronze`) is not in the job: in a real plant bronze would be filled by
ingestion from MES/ERP, and here the synthetic data only needs creating once.
