"""Airflow DAG: one task per region, twice a day; a failing region never blocks the others.

Deploy by putting this repo on the Airflow workers' PYTHONPATH and setting MEENVAZHI_DB_URL / MEENVAZHI_SITE_DIR.
"""
from __future__ import annotations

import os
from datetime import datetime, timedelta
from pathlib import Path

try:  # Airflow 3
    from airflow.sdk import dag, task
except ImportError:  # Airflow 2.x
    from airflow.decorators import dag, task

from meenvazhi.config import REGIONS


@dag(
    dag_id="meenvazhi",
    schedule="30 0,9 * * *",
    start_date=datetime(2026, 12, 1),
    catchup=False,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=15)},
    tags=["fisheries", "satellite", "pfz"],
)
def meenvazhi():
    for rid in REGIONS:

        @task(task_id=f"pfz_{rid.replace('-', '_')}")
        def run_region(region_id: str = rid) -> dict:
            from meenvazhi.config import Settings
            from meenvazhi.pipeline import run

            out = Path(os.environ.get("MEENVAZHI_SITE_DIR", "/opt/airflow/site"))
            p = run(out, os.environ.get("MEENVAZHI_DB_URL"), Settings(region=REGIONS[region_id]))
            return {"region": region_id, "zones": p["zones_count"], "advisories": len(p["advisories"])}

        run_region()


meenvazhi()
