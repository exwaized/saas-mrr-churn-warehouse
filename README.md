# Orchestrated Warehouse — Airflow + dbt (SaaS MRR)

A daily-scheduled transformation pipeline: Airflow orchestrates dbt, which
seeds raw SaaS billing data, builds a staging layer, then marts for
Monthly Recurring Revenue (MRR) and churn — with dbt tests enforcing data
quality at every layer.

```
raw CSVs (seed)  -->  staging views (clean/cast)  -->  marts (business logic)
  customers            stg_customers                   dim_customers
  subscriptions   -->  stg_subscriptions         -->    dim_plans
  payments             stg_payments                     fact_payments
  plans                stg_plans                        mart_mrr, mart_churn

Orchestrated by Airflow: dbt_seed >> dbt_run_staging >> dbt_run_marts >> dbt_test
```

## Why this design
- **dbt for transformation, Airflow for scheduling/dependencies** — the
  standard split in modern data stacks: dbt owns SQL logic and testing,
  Airflow owns *when* it runs and what happens on failure (retries,
  alerting, downstream triggers).
- **staging -> marts layering**: staging only cleans/casts/renames (1:1
  with source), marts encode actual business logic (MRR, churn). Keeps
  "what changed in the source" separate from "what the business cares
  about."
- **MRR from subscription state, not payments**: Monthly Recurring Revenue
  is defined by which subscriptions were *active* during the month, not
  whether that month's charge succeeded — collections risk is a separate
  concern, visible in `fact_payments`.
- **Tests as a first-class model output**: `not_null`/`unique`/
  `accepted_values`/`relationships` tests catch broken source data before
  it reaches a mart; a singular test (`tests/assert_mrr_non_negative.sql`)
  catches a business-logic violation no generic test can express.
- **dbt-duckdb adapter locally, swap to Redshift/Snowflake in prod** — only
  `profiles.yml` changes; no model SQL does. That portability is the point
  of dbt adapters.

## A real bug this caught
`dbt seed` infers column types from the CSV — it silently typed `end_date`
as a native `DATE` (nulling the empty strings for still-active
subscriptions) rather than `VARCHAR`. My first staging model wrote
`nullif(end_date, '')` assuming a text column, which then tried to compare
a `DATE` against a string literal and errored. Fixed by trusting the
seed's inferred type directly: `cast(end_date as date)`.

## Run it locally (no Airflow/Docker needed)
`local_test/run_pipeline_local.py` runs the *real* dbt project (seed, run,
test) against a local DuckDB file — the exact same `dbt_project/` the
Airflow DAG orchestrates in production.

```bash
python scripts/generate_seed_data.py
python local_test/run_pipeline_local.py
```

Prints the MRR-by-plan-by-month table, total MRR trend, and cancellations
by month/plan, after confirming all 22 dbt tests pass.

## Run it with real Airflow (Docker)
```bash
docker compose -f infra/docker-compose.yml up airflow-init
docker compose -f infra/docker-compose.yml up
# open http://localhost:8080 (airflow / airflow), trigger the "saas_mrr_warehouse" DAG
```
In production, point `dags/saas_mrr_dag.py` at a real warehouse by
changing `dbt_project/profiles.yml`'s target (e.g. to `dbt-redshift`), not
the DAG or the models.

## Files
| Path | Purpose |
|---|---|
| `scripts/generate_seed_data.py` | Synthetic SaaS billing data (customers/subscriptions/payments) |
| `dbt_project/seeds/` | Raw CSVs loaded by `dbt seed` |
| `dbt_project/models/staging/` | 1:1 cleaned views over the raw seeds, with schema tests |
| `dbt_project/models/marts/` | Business-logic tables: dims, fact_payments, mart_mrr, mart_churn |
| `dbt_project/tests/` | Singular (custom-SQL) data test |
| `dags/saas_mrr_dag.py` | Airflow DAG orchestrating `dbt seed/run/test` |
| `infra/docker-compose.yml` | Local Airflow (LocalExecutor + Postgres) to run the real DAG |
| `local_test/run_pipeline_local.py` | Runs the real dbt project against DuckDB, no Airflow needed |
