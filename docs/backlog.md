# Backlog: Databricks View Validation & Quality KPI Framework

Two one-week sprints. Each story is one card on the GitHub Projects board.
**Owner** says who does the work: *Hemant* = you write it yourself,
*Pair* = code is drafted for you and you review and explain it.

Points use a simple 1 / 2 / 3 / 5 scale (relative effort, not hours).

---

## Sprint 1: data foundation and validation (steps 1–5)

Goal: a running pipeline in Databricks Free Edition, from synthetic data to
validated views, with test results stored in a Delta table.

### S1-01 Repo and Git folder setup · 2 pts · Pair
As a developer, I want the GitHub repo connected to a Databricks Git folder,
so that all notebooks and SQL live in version control.
- [ ] Folders `notebooks/`, `sql/`, `tests/`, `docs/` and a README skeleton exist
- [ ] Repo is cloned as a Git folder in the Free Edition workspace
- [ ] A commit made in Databricks shows up on GitHub (and the other way round)

### S1-02 Synthetic data generator · 5 pts · Pair
As a data engineer, I want 12 months of synthetic production quality data,
so that I can build and test views without any real company data.
- [ ] Tables `production_orders`, `inspections`, `scrap`, `customer_complaints`
      written as Delta tables in Unity Catalog
- [ ] Fixed random seed: two runs give identical tables
- [ ] Complaints carry English free-text descriptions and a true defect category

### S1-03 Planted data problems · 3 pts · Pair
As a tester, I want known errors in the raw data, recorded in a manifest,
so that I can prove the validation tests catch them.
- [ ] Duplicates, nulls, orphan keys, negative quantities and dates out of order
      are inserted on purpose
- [ ] Every planted problem is listed with table, row keys and type in a
      manifest file (and a Delta table) produced by the generator

### S1-04 Bronze layer · 1 pt · Pair
As a data engineer, I want the raw data kept unchanged in bronze tables,
so that every cleaning step can be traced back to the source.
- [ ] One bronze Delta table per source table, row counts equal to the generator output

### S1-05 Silver layer with documented cleaning rules · 3 pts · Pair
As a data engineer, I want cleaned silver tables,
so that the views are built on trustworthy data.
- [ ] Each cleaning rule (dedupe, null handling, orphan removal, sign/date fixes)
      is written down in `docs/cleaning_rules.md` with its reason
- [ ] Rows removed or changed per rule are counted, not guessed

### S1-06 KPI definitions · 2 pts · **Hemant**
As the quality analyst, I want written business definitions for scrap rate,
first pass yield and complaint rate, so that everyone reads the numbers the same way.
- [ ] Formula, numerator, denominator, grain (month / plant / product family)
      and edge cases (zero production) written in `docs/kpi_definitions.md`

### S1-07 Base and KPI views · 3 pts · **Hemant** (KPI SQL) + Pair (base views)
As a report user, I want SQL views on the silver tables,
so that KPIs are always computed from current data in one agreed way.
- [ ] Base views created by `sql/` scripts
- [ ] Three KPI views (scrap rate, FPY, complaint rate) written by Hemant, reviewed
- [ ] Short note on views vs tables in Databricks in the docs

### S1-08 Validation framework · 5 pts · Pair
As a tester, I want one reusable test suite run against every view,
so that each view is checked the same way.
- [ ] Tests: row count vs source, nulls on keys, uniqueness, referential integrity,
      reconciliation (scrap ≤ produced, KPI totals = base tables), rates in [0, 1]
- [ ] Results appended to a `test_results` Delta table: view, test, status,
      failing rows, run timestamp

### S1-09 Planted-problem detection check · 2 pts · Pair
As a tester, I want each planted problem matched to the test that caught it,
so that I can show the tests work and spot gaps.
- [ ] A query joins the manifest to `test_results` on bronze tables
- [ ] Table "planted problem → caught by test" generated from an actual run

---

## Sprint 2: documentation, AI use case and reporting (steps 6–9)

Goal: documented views with live test status, an evaluated AI classifier,
a monthly Q-KPI report and a README where every number comes from a run.

### S2-01 View documentation template · 2 pts · Pair
As a view owner, I want every view documented in the same format,
so that others can use the views without asking me.
- [ ] `docs/views/<view>.md` per view: purpose, sources, logic, owner,
      refresh, tests

### S2-02 Auto-generated test status in docs · 2 pts · Pair
As a reader, I want each view's latest test results in its doc,
so that I can trust the doc is current.
- [ ] A script fills the "latest test status" section from `test_results`
- [ ] Re-running it after a new test run updates the docs

### S2-03 Spike: free models in Free Edition · 1 pt · Pair
As a developer, I want to know which foundation models Free Edition offers at no cost,
so that the AI use case stays free.
- [ ] Findings written down; decision made: Databricks-hosted model, or a local
      scikit-learn baseline if nothing free is available

### S2-04 Labelled evaluation set · 3 pts · **Hemant**
As the evaluator, I want 100 complaint descriptions labelled by hand,
so that model accuracy is measured against my own judgement.
- [ ] 100 rows sampled with a fixed seed, labelled by Hemant without looking at the
      generator's true category
- [ ] Labels stored in the repo (synthetic text only)

### S2-05 Complaint classifier and evaluation · 5 pts · Pair
As a quality engineer, I want complaints sorted into defect categories automatically,
so that recurring defects show up faster.
- [ ] Keyword baseline and model classifier both run on the 100 labelled rows
- [ ] Accuracy, confusion matrix and 5 example errors reported for both

### S2-06 Monthly Q-KPI report · 3 pts · Pair
As a quality manager, I want scrap rate, FPY and complaint rate by month, plant
and product family, so that I can see trends at a glance.
- [ ] Databricks dashboard (or notebook report) built on the KPI views
- [ ] Screenshots saved for the README

### S2-07 Scheduled refresh · 2 pts · Pair
As a quality manager, I want the report refreshed automatically,
so that I don't depend on someone running notebooks.
- [ ] Databricks Job runs generator-independent steps (silver → views → tests → docs)
      on a schedule, if Free Edition quotas allow
- [ ] If not allowed: documented how it would be scheduled and why it isn't

### S2-08 README with real results · 3 pts · Pair
As a recruiter or interviewer, I want one page that explains the project,
so that I can judge the work in five minutes.
- [ ] Scenario, Mermaid architecture diagram, test results, planted-problem table,
      AI results, screenshots, how to run in Free Edition, limitations
- [ ] Every number copied from an actual run; no placeholders left (checked by a grep)

---

## Totals

| Sprint | Stories | Points |
|--------|---------|--------|
| 1 | 9 | 26 |
| 2 | 8 | 21 |

## Putting this on GitHub Projects

1. On GitHub: *Projects → New project → Board*. Name it after the repo.
2. *Settings → Custom fields → New field → Iteration*, call it "Sprint",
   duration 1 week. Add a *Number* field "Points" if you want the estimates.
3. Add each story as an item (title = `S1-01 Repo and Git folder setup`,
   body = the story text and checklist). Draft items are enough; convert them to
   issues once the repo exists so commits can close them (`Closes #12`).
4. Set Sprint and Points on each card. Columns: Todo → In progress → Review → Done.
