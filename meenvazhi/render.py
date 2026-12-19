"""Write the publishable artefacts: GeoJSON, JSON advisory, raster overlays and a static map PNG."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from .analysis import ScoreResult, Zone
from .config import Harbour
from .grid import Grid

WEB_DIR = Path(__file__).parent / "web"


def zone_geometry(z: Zone, grid: Grid) -> dict:
    """MultiPolygon made of the zone's grid cells (exact footprint, no smoothing claims)."""
    polys = [[[[x0, y0], [x1, y0], [x1, y1], [x0, y1], [x0, y0]]] for x0, y0, x1, y1 in z.cell_bounds(grid)]
    rounded = [[[[round(x, 4), round(y, 4)] for x, y in ring] for ring in poly] for poly in polys]
    return {"type": "MultiPolygon", "coordinates": rounded}


def zones_geojson(zones: list[Zone], grid: Grid) -> dict:
    feats = []
    for z in zones:
        feats.append({
            "type": "Feature",
            "geometry": zone_geometry(z, grid),
            "properties": {"zone_id": z.zone_id, "score": round(z.score, 3), "area_km2": round(z.area_km2),
                           "sst_c": round(z.sst_c, 2),
                           "chl_mg_m3": None if z.chl_mg_m3 is None else round(z.chl_mg_m3, 3),
                           "confidence": z.confidence, "lat": round(z.lat, 4), "lon": round(z.lon, 4)},
        })
    return {"type": "FeatureCollection", "features": feats}


def grid_bounds(grid: Grid) -> list[list[float]]:
    h = grid.res / 2
    return [[float(grid.lats[0] - h), float(grid.lons[0] - h)], [float(grid.lats[-1] + h), float(grid.lons[-1] + h)]]


def save_overlay(path: Path, field: np.ndarray, cmap: str, vmin: float, vmax: float) -> None:
    """Transparent raster for the web map (row 0 = southernmost, hence origin='lower')."""
    rgba = plt.get_cmap(cmap)(np.clip((field - vmin) / (vmax - vmin), 0, 1))
    rgba[..., 3] = np.where(np.isfinite(field), 0.65, 0.0)
    plt.imsave(path, rgba, origin="lower")


def save_static_map(path: Path, grid: Grid, sst: np.ndarray, chl: np.ndarray, res: ScoreResult,
                    zones: list[Zone], harbours: tuple[Harbour, ...], title: str) -> None:
    ext = [grid.lons[0] - grid.res / 2, grid.lons[-1] + grid.res / 2, grid.lats[0] - grid.res / 2, grid.lats[-1] + grid.res / 2]
    fig, axes = plt.subplots(1, 3, figsize=(15, 6.8), constrained_layout=True)
    panels = [
        (sst, "turbo", "Sea surface temperature (°C)", None),
        (np.log10(np.where(chl > 0, chl, np.nan)), "viridis", "Chlorophyll-a, log10(mg/m³)", None),
        (res.score, "magma", "Fishing-zone score (0–1)", (0, 1)),
    ]
    for ax, (f, cmap, label, lim) in zip(axes, panels):
        ax.set_facecolor("#d9d4c7")  # land / no data
        kw = {"vmin": lim[0], "vmax": lim[1]} if lim else {}
        im = ax.imshow(f, origin="lower", extent=ext, cmap=cmap, aspect="equal", **kw)
        fig.colorbar(im, ax=ax, shrink=0.8, label=label)
        ax.set_xlabel("Longitude °E")
        ax.set_ylabel("Latitude °N")
    for z in zones:
        for x0, y0, x1, y1 in z.cell_bounds(grid):
            axes[2].add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec="cyan", lw=0.6))
        axes[2].annotate(z.zone_id, (z.lon, z.lat), color="white", fontsize=8, ha="center", weight="bold")
    for ax in axes:
        ax.scatter([h.lon for h in harbours], [h.lat for h in harbours], marker="^", c="red", s=28, zorder=5)
    for h in harbours:
        axes[2].annotate(h.name.split(" ")[0], (h.lon, h.lat), xytext=(4, -3), textcoords="offset points", fontsize=7)
    fig.suptitle(title)
    fig.savefig(path, dpi=110)
    plt.close(fig)


def write_site(out: Path, payload: dict, geojson: dict, grid: Grid, sst: np.ndarray, chl: np.ndarray,
               res: ScoreResult, zones: list[Zone], harbours: tuple[Harbour, ...]) -> None:
    """Write one region's data under data/<region_id>/ and keep data/regions.json as the index."""
    rid = payload["region_id"]
    ddir = out / "data" / rid
    ddir.mkdir(parents=True, exist_ok=True)
    payload = dict(payload, bounds=grid_bounds(grid))
    (ddir / "latest.json").write_text(json.dumps(payload, indent=1, ensure_ascii=False))
    (ddir / "zones.geojson").write_text(json.dumps(geojson))
    save_overlay(ddir / "score.png", res.score, "magma", 0, 1)
    save_overlay(ddir / "sst.png", sst, "turbo", float(np.nanpercentile(sst, 2)), float(np.nanpercentile(sst, 98)))
    save_static_map(ddir / "map.png", grid, sst, chl, res, zones, harbours,
                    f"Potential fishing zones — {payload['region']} — {payload['run_date']}")
    index_path = out / "data" / "regions.json"
    index = json.loads(index_path.read_text()) if index_path.exists() else {"regions": []}
    entry = {"id": rid, "name": payload["region"], "bounds": payload["bounds"], "run_date": payload["run_date"],
             "zones_count": payload["zones_count"],
             "group": payload.get("region_group", ""),
             # harbour list with today's sea state, for the worldwide harbour picker
             "harbours": [{"name": h["name"], "state": h["state"], "lat": h["lat"], "lon": h["lon"],
                           "level": h["sea"][0]["level"] if h.get("sea") else "unknown"}
                          for h in payload.get("harbours", [])]}
    index["regions"] = sorted([r for r in index["regions"] if r["id"] != rid] + [entry], key=lambda r: r["name"])
    index_path.write_text(json.dumps(index, indent=1, ensure_ascii=False))
    for f in WEB_DIR.iterdir():
        if f.is_file():
            shutil.copy(f, out / f.name)
    # Stamp the build id into the service worker (new cache name) and the asset URLs (cache-busting),
    # so phones and browsers pick up new app code immediately after each publish.
    for name in ("sw.js", "index.html"):
        f = out / name
        f.write_text(f.read_text().replace("__BUILD__", payload.get("build", "dev")))
