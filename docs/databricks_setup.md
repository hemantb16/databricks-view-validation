# Running this repo in Databricks Free Edition

## 1. Free Edition in one paragraph

Databricks Free Edition is a free, serverless-only workspace (no credit card).
"Serverless" means you never create or size a cluster: notebooks, SQL and Jobs
run on compute that Databricks starts for you. The price is a daily quota. If
you use too much, compute stops for the rest of the day, so the data here is
kept small (about 6,000 orders). Free Edition limits, as written in the docs
(updated Nov 2026): one SQL warehouse (2X-Small), at most 5 concurrent job tasks,
no GPU model serving, and "certain models not available".

## 2. Connect GitHub with a Git folder

A **Git folder** is a folder in the Databricks workspace that is a clone of a Git
repository. You pull, commit and push from the Databricks UI, so the code lives in
GitHub, not only in the workspace.

1. On GitHub create a **fine-grained personal access token** for this repo only:
   *Settings → Developer settings → Personal access tokens → Fine-grained*,
   repository access = this repo, permission *Contents: Read and write*.
   Pick a short expiry date.
2. In Databricks: *your avatar → Settings → Linked accounts → Git integration*,
   provider *GitHub*, paste your GitHub username and the token. You type the token
   yourself; it never goes into the repo.
3. *Workspace → Users → your name → Create → Git folder*, paste the repo's HTTPS
   URL. Databricks clones it.
4. Notebooks in `notebooks/` open as notebooks because each file starts with
   `# Databricks notebook source` (the "source" export format: plain `.py` files
   that diff cleanly in Git).
5. To save work: in the Git folder click the branch name → see the changed
   files → write a message → *Commit & Push*. Pull the same way.

## 3. Unity Catalog names used

Unity Catalog is Databricks' three-level namespace and permission layer:
`catalog.schema.table`. A **catalog** is the top container (often one per
environment or business unit), a **schema** groups related tables and views,
and every table, view and volume lives in exactly one schema.

Free Edition gives you a catalog called `workspace`. All notebooks take the
catalog as a widget with `workspace` as default, and create these schemas:

| Schema | Holds |
|---|---|
| `qkpi_bronze` | raw tables exactly as the source delivered them |
| `qkpi_silver` | cleaned tables plus `quarantine` (rejected rows and why) |
| `qkpi_gold` | views for consumers, including the three KPI views |
| `qkpi_quality` | `planted_problems`, `cleaning_log`, `test_results` |

The `qkpi_` prefix keeps them apart from anything else in the shared `workspace`
catalog.

## 4. Run order

Run the notebooks in order: `01_generate_bronze` → `02_silver` → `03_views` →
`04_validate` → `05_export_results` (writes the result CSVs and docs back into the
Git folder so you can commit them) → `06_classify_complaints` → `07_qkpi_report`.
The job described in `docs/report_and_job.md` runs steps 02–05 and 07 in one go.
