"""Runs only when MEENVAZHI_TEST_PG points at a PostgreSQL server (CI provides one)."""
import os
from datetime import date

import pytest

from meenvazhi.config import Settings
from meenvazhi.pipeline import run
from meenvazhi.storage import Store
from tests.test_pipeline import REGION, fake_erddap

PG = os.environ.get("MEENVAZHI_TEST_PG")
pytestmark = [pytest.mark.integration, pytest.mark.skipif(not PG, reason="MEENVAZHI_TEST_PG not set")]


def test_postgres_round_trip_is_idempotent(tmp_path):
    s = Store(PG)
    for t in ("pfz_advisories", "pfz_zones", "pfz_runs"):
        s.query(f"SELECT 1 FROM {t} LIMIT 1")  # schema exists
    s.conn.execute("DELETE FROM pfz_advisories"); s.conn.execute("DELETE FROM pfz_zones"); s.conn.execute("DELETE FROM pfz_runs")
    s.conn.commit()
    s.close()
    p1 = run(tmp_path, PG, Settings(region=REGION), get=fake_erddap, today=date(2026, 12, 19))
    run(tmp_path, PG, Settings(region=REGION), get=fake_erddap, today=date(2026, 12, 19))
    s = Store(PG)
    assert s.query("SELECT COUNT(*) AS n FROM pfz_runs WHERE region_id = ?", ("test",))[0]["n"] == 1
    assert s.query("SELECT COUNT(*) AS n FROM pfz_zones WHERE region_id = ?", ("test",))[0]["n"] == p1["zones_count"]
    s.close()
