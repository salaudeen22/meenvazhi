from dataclasses import FrozenInstanceError, replace
from datetime import date

import numpy as np
import pytest

from meenvazhi.advisory import advise, utility
from meenvazhi.analysis import chl_suitability, coastal_ring, extract_zones, gradient_magnitude, robust_normalise, score, smooth3
from meenvazhi.config import CHL, SST, AdvisoryConfig, Harbour, QualityConfig, Region, ScoringConfig
from meenvazhi.erddap import build_url, parse_csv
from meenvazhi.geo import compass_point, format_latlon, haversine_km, initial_bearing_deg
from meenvazhi.grid import Grid, composite
from meenvazhi.quality import run_checks

REGION = Region("test", 10.0, 11.0, 74.0, 75.0, grid_res_deg=0.1)


# ---------- geo ----------
def test_haversine_one_degree_latitude():
    assert haversine_km(10, 75, 11, 75) == pytest.approx(111.2, abs=0.3)


def test_haversine_known_city_pair():
    # Mumbai -> Pune is ~120 km in a straight line
    assert 115 < haversine_km(19.0760, 72.8777, 18.5204, 73.8567) < 125


@pytest.mark.parametrize("lat2,lon2,expected", [(11, 75, 0), (10, 76, 90), (9, 75, 180), (10, 74, 270)])
def test_bearing_cardinal(lat2, lon2, expected):
    b = initial_bearing_deg(10, 75, lat2, lon2)
    assert min(abs(b - expected), 360 - abs(b - expected)) < 0.5


@pytest.mark.parametrize("deg,name", [(0, "N"), (11, "N"), (12, "NNE"), (248, "WSW"), (270, "W"), (349, "N"), (340, "NNW")])
def test_compass(deg, name):
    assert compass_point(deg) == name


def test_format_latlon_degrees_minutes():
    assert format_latlon(12.5, 74.25) == "12°30.0'N 74°15.0'E"
    assert format_latlon(9.99999, 76.0) == "10°00.0'N 76°00.0'E"  # minute rounding carries over


# ---------- erddap ----------
def test_build_url_descending_latitude_and_altitude():
    u = build_url(CHL, REGION, 8)
    assert "chlor_a%5Blast-7:1:last%5D%5B(0.0)%5D%5B(11.0):2:(10.0)%5D%5B(74.0):2:(75.0)%5D" in u


def test_build_url_single_day_sst():
    assert "analysed_sst%5Blast%5D%5B(10.0):1:(11.0)%5D" in build_url(SST, REGION, 1)


def test_parse_csv_skips_units_and_nan():
    text = ("time,altitude,latitude,longitude,chlor_a\n"
            "UTC,m,degrees_north,degrees_east,mg m^-3\n"
            "2026-12-16T12:00:00Z,0.0,10.5,74.5,0.4\n"
            "2026-12-16T12:00:00Z,0.0,10.5,74.6,NaN\n"
            "2026-12-17T12:00:00Z,0.0,10.5,74.5,0.6\n")
    obs = parse_csv(text, "chlor_a")
    assert obs.days == [date(2026, 12, 16), date(2026, 12, 17)]
    assert obs.by_day[date(2026, 12, 16)] == [(10.5, 74.5, 0.4)]


def test_parse_csv_rejects_wrong_columns():
    with pytest.raises(ValueError):
        parse_csv("a,b\nx,y\n", "chlor_a")


# ---------- grid ----------
def test_block_mean_and_composite_median():
    g = Grid.for_region(REGION)
    assert g.shape == (10, 10)
    m = g.block_mean([(10.05, 74.05, 1.0), (10.06, 74.04, 3.0), (20.0, 74.0, 99.0)])  # last point outside
    assert m[0, 0] == 2.0 and np.isnan(m[1, 1])

    from meenvazhi.erddap import Observations
    obs = Observations("v", {date(2026, 1, 1): [(10.05, 74.05, 1.0)], date(2026, 1, 2): [(10.05, 74.05, 5.0)],
                             date(2026, 1, 3): [(10.05, 74.05, 2.0), (10.95, 74.95, 7.0)]})
    c = composite(g, obs)
    assert c[0, 0] == 2.0  # median ignores the 5.0 outlier
    assert c[9, 9] == 7.0  # cloud-free on one day is enough


def test_cell_area_shrinks_with_latitude():
    g = Grid.for_region(REGION)
    a = g.cell_area_km2()
    assert a[0, 0] > a[-1, 0] and a[0, 0] == pytest.approx(11.13 * 11.13 * np.cos(np.radians(10.05)), rel=1e-3)


# ---------- analysis ----------
def test_gradient_of_linear_field_is_exact():
    g = Grid.for_region(REGION)
    # +1 degC per grid row (0.1 deg latitude = 11.132 km)
    f = np.repeat(np.arange(10, dtype=float)[:, None], 10, axis=1)
    gm = gradient_magnitude(f, g)
    assert np.allclose(gm, 1 / 11.132, rtol=1e-3)


def test_robust_normalise_bounds_and_constant():
    x = np.arange(100, dtype=float)
    n = robust_normalise(x)
    assert n.min() == 0 and n.max() == 1
    assert np.all(robust_normalise(np.ones(5)) == 0)


def test_chl_suitability_trapezoid():
    cfg = ScoringConfig()
    v = chl_suitability(np.array([0.05, 0.1, 1.0, 3.0, 10.0, 50.0, np.nan]), cfg)
    assert v[0] == 0 and v[1] == 0 and v[2] == 1 and v[3] == 1 and v[4] == 0 and v[5] == 0 and np.isnan(v[6])  # cloud stays unknown


def test_coastal_ring_and_smooth():
    sea = np.ones((5, 5), dtype=bool)
    sea[:, 4] = False  # land column on the east
    ring = coastal_ring(sea, 1)
    assert ring[:, 3].all() and not ring[:, :3].any()
    x = np.array([[1.0, 2.0], [3.0, np.nan]])
    s = smooth3(x)
    assert s[0, 0] == pytest.approx(2.0) and np.isnan(s[1, 1])


def synthetic_ocean(n=40):
    """Warm west / cool east with a sharp front in the middle and a chlorophyll patch on it; land in the far east."""
    region = Region("syn", 10.0, 10.0 + n * 0.1, 70.0, 70.0 + n * 0.1)
    g = Grid.for_region(region)
    sst = np.full(g.shape, 29.0)
    sst[:, n // 2:] = 27.0  # 2 degC front
    chl = np.full(g.shape, 0.15)
    chl[n // 3: 2 * n // 3, n // 2 - 3: n // 2 + 3] = 1.0
    sst[:, -3:] = np.nan  # land
    chl[:, -3:] = np.nan
    return region, g, sst, chl


def test_score_and_zones_find_the_front():
    _, g, sst, chl = synthetic_ocean()
    cfg = ScoringConfig()
    res = score(sst, chl, g, cfg)
    assert np.isnan(res.score[:, -4:]).all()  # land + coastal ring
    zones = extract_zones(res, sst, chl, g, cfg)
    assert zones, "expected at least one zone"
    best = zones[0]
    front_lon = g.lons[len(g.lons) // 2]
    assert abs(best.lon - front_lon) < 0.35
    assert best.chl_mg_m3 is not None and best.chl_mg_m3 > 0.3
    assert best.confidence == "high"
    assert [z.zone_id for z in zones] == [f"Z{i:02d}" for i in range(1, len(zones) + 1)]
    # non-maximum suppression keeps centres apart
    for a in zones:
        for b in zones:
            if a is not b:
                assert haversine_km(a.lat, a.lon, b.lat, b.lon) > 30


def test_cloud_gap_lowers_confidence():
    _, g, sst, chl = synthetic_ocean()
    chl[:] = np.nan
    res = score(sst, chl, g, ScoringConfig())
    zones = extract_zones(res, sst, chl, g, ScoringConfig())
    assert zones and all(z.confidence == "medium" and z.chl_mg_m3 is None for z in zones)


# ---------- advisory ----------
def test_advisory_range_rank_and_text():
    _, g, sst, chl = synthetic_ocean()
    cfg = ScoringConfig()
    zones = extract_zones(score(sst, chl, g, cfg), sst, chl, g, cfg)
    z = zones[0]
    near = Harbour("Near", "X", z.lat, z.lon + 0.3)
    far = Harbour("Far", "X", z.lat + 5, z.lon)
    adv = advise([near, far], zones, AdvisoryConfig(max_range_km=100))
    assert {a.harbour for a in adv} == {"Near"}
    first = next(a for a in adv if a.rank == 1)
    assert first.compass in {"W", "WSW", "WNW"}
    assert "km" in first.text and "nautical miles" in first.text and first.position in first.text


def test_utility_prefers_near_when_scores_close():
    cfg = AdvisoryConfig(max_range_km=120, distance_penalty=0.4)
    assert utility(0.80, 20, cfg) > utility(0.85, 110, cfg)
    assert utility(1.0, 110, cfg) > utility(0.5, 5, cfg)


# ---------- quality ----------
def test_quality_gate():
    _, _g, sst, chl = synthetic_ocean()
    ok = run_checks(sst, chl, date(2026, 12, 17), date(2026, 12, 16), date(2026, 12, 19), QualityConfig())
    assert ok.publishable and not ok.warnings
    stale = run_checks(sst, chl, date(2026, 12, 1), None, date(2026, 12, 19), QualityConfig())
    assert not stale.publishable
    cloudy = run_checks(sst, np.full_like(chl, np.nan), date(2026, 12, 18), date(2026, 12, 18), date(2026, 12, 19), QualityConfig())
    assert cloudy.publishable and any(c.name == "chl_coverage" for c in cloudy.warnings)
    hot = sst.copy()
    hot[0, 0] = 45
    assert not run_checks(hot, chl, date(2026, 12, 18), date(2026, 12, 18), date(2026, 12, 19), QualityConfig()).publishable


def test_settings_are_frozen():
    with pytest.raises(FrozenInstanceError):
        replace(ScoringConfig(), w_sst_front=1).w_sst_front = 2  # type: ignore[misc]
