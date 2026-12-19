"""End-to-end daily run: extract -> grid -> quality gate -> score -> zones -> advisories -> store -> publish."""
from __future__ import annotations

import logging
from dataclasses import asdict
from datetime import UTC, date, datetime
from pathlib import Path

import numpy as np

from . import erddap, marine
from .advisory import advise, utility
from .analysis import extract_zones, score
from .config import CHL, SST, Settings
from .grid import Grid, composite
from .quality import run_checks
from .render import write_site, zone_geometry, zones_geojson
from .storage import Store

log = logging.getLogger(__name__)


def run(out_dir: Path, db_url: str | None = None, settings: Settings | None = None,
        get: erddap.HttpGet = erddap.http_get, today: date | None = None,
        weather_get: erddap.HttpGet | None = None) -> dict:
    s = settings or Settings()
    today = today or datetime.now(UTC).date()
    grid = Grid.for_region(s.region)

    # 1. Extract
    sst_obs = erddap.fetch(SST, s.region, s.sst_days, get)
    chl_obs = erddap.fetch(CHL, s.region, s.chl_composite_days, get)
    log.info("SST days %s, chlorophyll days %s", sst_obs.days, chl_obs.days)

    # 2. Grid: SST = mean of last few analyses (smooths day-to-day noise); chlorophyll = cloud-gap median composite
    sst = composite(grid, sst_obs, how="mean")
    chl = composite(grid, chl_obs, how="median")
    chl = np.where(np.isfinite(sst), chl, np.nan)  # chlorophyll over land pixels is meaningless
    lo, hi = s.quality.chl_range
    with np.errstate(invalid="ignore"):
        bad = np.isfinite(chl) & ((chl < lo) | (chl > hi))
    if bad.any():  # retrieval artefacts (glint, cloud edges): drop the pixel, don't distrust the whole map
        log.warning("masked %d out-of-range chlorophyll cells", int(bad.sum()))
        chl = np.where(bad, np.nan, chl)
    sst_day = sst_obs.days[-1] if sst_obs.days else None
    chl_day = chl_obs.days[-1] if chl_obs.days else None

    # 3. Quality gate
    qrep = run_checks(sst, chl, sst_day, chl_day, today, s.quality)
    for c in qrep.checks:
        log.log(logging.INFO if c.passed else logging.WARNING, "quality %-12s %s %s", c.name,
                "ok " if c.passed else "FAIL", c.detail)
    if not qrep.publishable:
        raise RuntimeError("quality gate failed: " + "; ".join(c.detail for c in qrep.checks if not c.passed))

    # 4. Analyse
    res = score(sst, chl, grid, s.scoring)
    zones = extract_zones(res, sst, chl, grid, s.scoring)
    if qrep.warnings:  # degrade, never overstate
        for z in zones:
            z.confidence = "medium" if z.confidence == "high" else "low"
    harbours = s.region.harbours
    advisories = advise(harbours, zones, s.advisory)

    sea = np.isfinite(sst)
    coverage = float((np.isfinite(chl) & sea).sum() / max(int(sea.sum()), 1))
    zone_dicts = [dict({k: v for k, v in asdict(z).items() if k != "cells"}, geometry=zone_geometry(z, grid))
                  for z in zones]
    adv_dicts = [a.to_dict() for a in advisories]

    # 4b. Sea-state safety for every zone and harbour (never blocks publishing)
    pts = [(z.lat, z.lon) for z in zones] + [(h.lat, h.lon) for h in harbours]
    fc = marine.forecast(pts, days=2, get=weather_get or get)
    zone_sea = {z.zone_id: f["days"] for z, f in zip(zones, fc)}
    harbour_info = [dict(asdict(h), sea=f["days"], sunrise=f["sunrise"], sunset=f["sunset"])
                    for h, f in zip(harbours, fc[len(zones):])]
    for zd in zone_dicts:
        zd["sea"] = zone_sea.get(zd["zone_id"], [])
    for ad in adv_dicts:
        ad["sea"] = zone_sea.get(ad["zone_id"], [])
    adv_dicts = rerank_by_sea(adv_dicts, s)
    payload = {
        "run_date": today.isoformat(),
        "region": s.region.name,
        "region_id": s.region.id,
        "region_group": s.region.group,
        "sst_date": sst_day.isoformat() if sst_day else None,
        "chl_last_date": chl_day.isoformat() if chl_day else None,
        "chl_composite_days": s.chl_composite_days,
        "chl_coverage": round(coverage, 3),
        "zones_count": len(zones),
        "publishable": qrep.publishable,
        "quality": qrep.to_dicts(),
        "created_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "harbours": harbour_info,
        "fishing_ban": s.region.fishing_ban,
        "emergency": [{"label": a, "number": n} for a, n in s.region.emergency],
        "authority": {"name": s.region.authority[0], "url": s.region.authority[1]} if s.region.authority else None,
        "build": datetime.now(UTC).strftime("%Y%m%d%H%M"),
        "zones": [{k: v for k, v in z.items() if k != "geometry"} for z in zone_dicts],
        "advisories": adv_dicts,
        "sources": {
            "sst": f"NOAA CoastWatch {SST.erddap_id} ({SST.variable})",
            "chlorophyll": f"NOAA CoastWatch {CHL.erddap_id} ({CHL.variable}), {s.chl_composite_days}-scene median",
            "sea_state": "Open-Meteo marine and weather forecast",
        },
    }

    # 5. Store + publish
    if db_url:
        store = Store(db_url)
        try:
            store.save_run(payload, zone_dicts, adv_dicts)
        finally:
            store.close()
    write_site(out_dir, payload, zones_geojson(zones, grid), grid, sst, chl, res, zones, harbours)
    log.info("published %d zones, %d advisories to %s", len(zones), len(advisories), out_dir)
    return payload


SEA_ORDER = {"safe": 0, "unknown": 1, "caution": 2, "danger": 3}


def rerank_by_sea(advisories: list[dict], s: Settings) -> list[dict]:
    """Safety first: a rough-sea zone never outranks a calm one, whatever its fish score."""
    out: list[dict] = []
    for harbour in dict.fromkeys(a["harbour"] for a in advisories):
        group = [a for a in advisories if a["harbour"] == harbour]
        group.sort(key=lambda a: (SEA_ORDER.get(a["sea"][0]["level"] if a["sea"] else "unknown", 1),
                                  -utility(a["score"], a["distance_km"], s.advisory)))
        for rank, a in enumerate(group, 1):
            a["rank"] = rank
        out.extend(group)
    return out
