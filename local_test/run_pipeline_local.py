"""
Runs the real dbt project (seed -> run -> test) against DuckDB, then prints
the MRR and churn marts. This exercises the exact same dbt models the
Airflow DAG (dags/saas_mrr_dag.py) orchestrates in production — only the
target changes (DuckDB file here, Redshift/Snowflake in prod).

Usage:
    python scripts/generate_seed_data.py
    python local_test/run_pipeline_local.py
"""
import os
import subprocess
import sys
from pathlib import Path

import duckdb

PROJECT_ROOT = Path(__file__).parent.parent
DBT_PROJECT_DIR = PROJECT_ROOT / "dbt_project"
WAREHOUSE_PATH = Path(__file__).parent / "warehouse.duckdb"


def run_dbt(*args):
    env = os.environ.copy()
    env["DBT_DUCKDB_PATH"] = str(WAREHOUSE_PATH)
    dbt_exe = Path(sys.executable).parent / ("dbt.exe" if os.name == "nt" else "dbt")
    cmd = [
        str(dbt_exe),
        *args,
        "--project-dir", str(DBT_PROJECT_DIR),
        "--profiles-dir", str(DBT_PROJECT_DIR),
    ]
    print(f"\n$ {' '.join(cmd)}")
    result = subprocess.run(cmd, env=env)
    if result.returncode != 0:
        print(f"dbt {args[0]} failed (exit {result.returncode})")
        sys.exit(result.returncode)


def main():
    seeds_dir = DBT_PROJECT_DIR / "seeds"
    if not (seeds_dir / "customers.csv").exists():
        print("Seed data not found. Run scripts/generate_seed_data.py first.")
        sys.exit(1)

    run_dbt("seed")
    run_dbt("run")
    run_dbt("test")

    print("\n--- mart_mrr (Monthly Recurring Revenue by plan) ---")
    con = duckdb.connect(str(WAREHOUSE_PATH))
    print(con.execute("SELECT * FROM mart_mrr ORDER BY month_start, plan_id").df().to_string(index=False))

    print("\n--- Total MRR by month ---")
    print(
        con.execute(
            "SELECT month_start, SUM(mrr) AS total_mrr FROM mart_mrr GROUP BY month_start ORDER BY month_start"
        ).df().to_string(index=False)
    )

    print("\n--- mart_churn (cancellations by month/plan) ---")
    print(con.execute("SELECT * FROM mart_churn ORDER BY month_start, plan_id").df().to_string(index=False))
    con.close()

    print(f"\nAll dbt tests passed. Warehouse file: {WAREHOUSE_PATH}")


if __name__ == "__main__":
    main()
