"""End-to-end run against a fake ERDDAP server: no network needed."""
import json
from datetime import date

import numpy as np

from meenvazhi.config import Harbour, Region, Settings
from meenvazhi.grid import Grid
from meenvazhi.pipeline import run
from meenvazhi.storage import Store

REGION = Region("Test coast", 10.0, 12.0, 73.0, 75.0, id="test", harbours=(Harbour("Port", "X", 11.0, 74.65),))


def fake_erddap(url: str) -> str:
    g = Grid.for_region(REGION)
    rows = []
    if "analysed_sst" in url:
        head = "time,latitude,longitude,analysed_sst\nUTC,degrees_north,degrees_east,degree_C\n"
        for day in ("2026-12-16", "2026-12-17"):
            for la in g.lats:
                for lo in g.lons:
                    if lo > 74.7:
                        continue  # land
                    v = 29.5 if lo < 73.9 else 27.8
                    rows.append(f"{day}T12:00:00Z,{la},{lo},{v}")
    else:
        head = "time,altitude,latitude,longitude,chlor_a\nUTC,m,degrees_north,degrees_east,mg m^-3\n"
        for day in ("2026-12-15", "2026-12-16"):
            for la in g.lats:
                for lo in g.lons:
                    if lo > 74.7:
                        continue
                    v = 0.9 if 73.6 < lo < 74.2 and 10.6 < la < 11.4 else 0.12
                    rows.append(f"{day}T12:00:00Z,0.0,{la},{lo},{v if (la * 10) % 3 else 'NaN'}")
    return head + "\n".join(rows) + "\n"


def test_end_to_end(tmp_path):
    settings = Settings(region=REGION)
    db = f"sqlite:///{tmp_path / 'm.db'}"
    payload = run(tmp_path / "site", db, settings, get=fake_erddap, today=date(2026, 12, 19))
    assert payload["publishable"] and payload["zones_count"] >= 1
    assert payload["sst_date"] == "2026-12-17" and payload["chl_last_date"] == "2026-12-16"

    site = tmp_path / "site"
    for f in ("index.html", "app.js", "style.css", "data/regions.json",
              "data/test/latest.json", "data/test/zones.geojson", "data/test/score.png", "data/test/sst.png", "data/test/map.png"):
        assert (site / f).exists(), f
    for f in ("index.html", "sw.js"):  # build id stamped for cache-busting
        assert "__BUILD__" not in (site / f).read_text(), f
    geo = json.loads((site / "data/test/zones.geojson").read_text())
    assert geo["type"] == "FeatureCollection" and len(geo["features"]) == payload["zones_count"]
    z = geo["features"][0]["properties"]
    assert 73.6 < z["lon"] < 74.3  # on the thermal front / chlorophyll patch

    # Idempotent: a second run for the same date replaces, never duplicates.
    run(tmp_path / "site", db, settings, get=fake_erddap, today=date(2026, 12, 19))
    s = Store(db)
    assert s.query("SELECT COUNT(*) AS n FROM pfz_runs")[0]["n"] == 1
    assert s.query("SELECT COUNT(*) AS n FROM pfz_zones")[0]["n"] == payload["zones_count"]
    s.close()


def test_bounds_cover_region(tmp_path):
    payload = run(tmp_path / "s", None, Settings(region=REGION), get=fake_erddap, today=date(2026, 12, 19))
    data = json.loads((tmp_path / "s/data/test/latest.json").read_text())
    (s, w), (n, e) = data["bounds"]
    assert np.isclose(s, 10.0) and np.isclose(w, 73.0) and np.isclose(n, 12.0) and np.isclose(e, 75.0)
    assert payload["advisories"] == data["advisories"]
