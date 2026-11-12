"""
Airflow DAG: orchestrates the dbt project that builds the SaaS MRR
warehouse. Runs daily — seeds raw data (stand-in for an upstream EL
tool landing fresh extracts), builds staging + mart models, then runs
dbt tests and fails loudly (alerting) if any data-quality test fails.

Deploy: drop this file into Airflow's dags/ folder (see infra/docker-compose.yml
for a local Airflow instance, or point MWAA/Composer/self-hosted Airflow at
this repo). Requires the `dbt-core` + warehouse adapter (e.g. dbt-redshift)
installed in the Airflow worker's environment, and a `DBT_PROJECT_DIR`
Airflow Variable or env var pointing at dbt_project/.
"""
from datetime import datetime

from airflow import DAG
from airflow.operators.bash import BashOperator

DBT_PROJECT_DIR = "{{ var.value.get('dbt_project_dir', '/opt/airflow/dbt_project') }}"
DBT_PROFILES_DIR = DBT_PROJECT_DIR

default_args = {
    "owner": "data-eng",
    "retries": 1,
}

with DAG(
    dag_id="saas_mrr_warehouse",
    description="Seed raw SaaS data, build dbt models, run data-quality tests",
    schedule="@daily",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    default_args=default_args,
    tags=["dbt", "warehouse", "saas-mrr"],
) as dag:

    dbt_seed = BashOperator(
        task_id="dbt_seed",
        bash_command=(
            f"dbt seed --project-dir {DBT_PROJECT_DIR} --profiles-dir {DBT_PROFILES_DIR}"
        ),
    )

    dbt_run_staging = BashOperator(
        task_id="dbt_run_staging",
        bash_command=(
            f"dbt run --project-dir {DBT_PROJECT_DIR} --profiles-dir {DBT_PROFILES_DIR} "
            "--select staging"
        ),
    )

    dbt_run_marts = BashOperator(
        task_id="dbt_run_marts",
        bash_command=(
            f"dbt run --project-dir {DBT_PROJECT_DIR} --profiles-dir {DBT_PROFILES_DIR} "
            "--select marts"
        ),
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=(
            f"dbt test --project-dir {DBT_PROJECT_DIR} --profiles-dir {DBT_PROFILES_DIR}"
        ),
    )

    dbt_seed >> dbt_run_staging >> dbt_run_marts >> dbt_test
