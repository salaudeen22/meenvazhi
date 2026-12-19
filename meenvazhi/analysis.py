"""Front detection, habitat scoring and zone extraction."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import ScoringConfig
from .grid import KM_PER_DEG, Grid


def gradient_magnitude(field: np.ndarray, grid: Grid) -> np.ndarray:
    """|grad(field)| per km, using true east-west cell width at each latitude.

    Cells next to land or gaps become NaN (np.gradient propagates NaN), which is
    desirable: we never claim a front we could not measure on both sides.
    """
    dy_km = grid.res * KM_PER_DEG
    dx_km = grid.res * KM_PER_DEG * np.cos(np.radians(grid.lats))[:, None]
    gy, gx = np.gradient(field)
    return np.hypot(gx / dx_km, gy / dy_km)


def robust_normalise(x: np.ndarray, lo_pct: float = 5, hi_pct: float = 95) -> np.ndarray:
    """Scale to 0..1 between the 5th and 95th percentile (outliers are clipped)."""
    finite = x[np.isfinite(x)]
    if finite.size == 0:
        return np.full_like(x, np.nan)
    lo, hi = np.percentile(finite, [lo_pct, hi_pct])
    if hi - lo < 1e-12:
        return np.where(np.isfinite(x), 0.0, np.nan)
    return np.clip((x - lo) / (hi - lo), 0, 1)


def chl_suitability(chl: np.ndarray, cfg: ScoringConfig) -> np.ndarray:
    """Trapezoid membership on log10(chlorophyll): 0 (oligotrophic) .. 1 (productive) .. 0 (bloom)."""
    with np.errstate(invalid="ignore", divide="ignore"):
        x = np.log10(chl)
    a, b, c, d = (np.log10(v) for v in (cfg.chl_low, cfg.chl_opt_low, cfg.chl_opt_high, cfg.chl_high))
    up = (x - a) / (b - a)
    down = (d - x) / (d - c)
    return np.clip(np.minimum(np.minimum(up, down), 1.0), 0.0, 1.0)


@dataclass
class ScoreResult:
    score: np.ndarray  # 0..1, NaN on land
    confidence: np.ndarray  # 2 = SST + chlorophyll, 1 = SST only (cloudy), 0 = land
    sst_front: np.ndarray  # degC per km
    chl_front: np.ndarray  # log10(mg/m3) per km
    # 0..1 components, kept so each zone can explain its score
    n_sst: np.ndarray | None = None
    n_chl: np.ndarray | None = None
    chl_level: np.ndarray | None = None


def score(sst: np.ndarray, chl: np.ndarray, grid: Grid, cfg: ScoringConfig) -> ScoreResult:
    sst_front = gradient_magnitude(sst, grid)
    with np.errstate(invalid="ignore", divide="ignore"):
        log_chl = np.log10(chl)
    chl_front = gradient_magnitude(log_chl, grid)

    n_sst = robust_normalise(sst_front)
    n_chl = robust_normalise(chl_front)
    level = chl_suitability(chl, cfg)

    full = cfg.w_sst_front * n_sst + cfg.w_chl_front * n_chl + cfg.w_chl_level * level
    has_chl = np.isfinite(n_chl) & np.isfinite(level)
    sea = np.isfinite(sst)
    # Under cloud we only have the thermal front; keep it but flag lower confidence.
    sst_only = n_sst
    out = np.where(has_chl, full, sst_only)
    out = np.where(sea, out, np.nan)
    # Cells on the coastline (gradient undefined) get the SST-only score of 0 rather than vanish.
    out = np.where(sea & ~np.isfinite(out), 0.0, out)
    conf = np.where(~sea, 0, np.where(has_chl, 2, 1)).astype(int)
    near = coastal_ring(sea, cfg.coast_buffer_cells)
    out = np.where(near, np.nan, out)
    conf = np.where(near, 0, conf)
    return ScoreResult(out, conf, sst_front, chl_front, n_sst, n_chl, level)


def coastal_ring(sea: np.ndarray, cells: int) -> np.ndarray:
    """Sea cells within `cells` grid steps (8-neighbourhood) of land."""
    land = ~sea
    near = np.zeros_like(sea, dtype=bool)
    if cells <= 0:
        return near
    padded = np.pad(land, cells, constant_values=False)
    rows, cols = sea.shape
    for di in range(-cells, cells + 1):
        for dj in range(-cells, cells + 1):
            near |= padded[cells + di: cells + di + rows, cells + dj: cells + dj + cols]
    return near & sea


@dataclass
class Zone:
    zone_id: str
    cells: list[tuple[int, int]]
    lat: float  # score-weighted centroid
    lon: float
    area_km2: float
    score: float
    sst_c: float
    chl_mg_m3: float | None
    confidence: str  # "high" | "medium"
    # Mean 0..1 score components over the zone's cells, plus the raw temperature change, for the "why" card.
    why: dict | None = None

    def cell_bounds(self, grid: Grid) -> list[tuple[float, float, float, float]]:
        h = grid.res / 2
        return [(grid.lons[j] - h, grid.lats[i] - h, grid.lons[j] + h, grid.lats[i] + h) for i, j in self.cells]


def smooth3(x: np.ndarray) -> np.ndarray:
    """NaN-aware 3x3 mean; NaN where the centre cell is NaN."""
    valid = np.isfinite(x)
    v = np.pad(np.where(valid, x, 0.0), 1)
    c = np.pad(valid.astype(float), 1)
    rows, cols = x.shape
    tot = sum(v[1 + di: 1 + di + rows, 1 + dj: 1 + dj + cols] for di in (-1, 0, 1) for dj in (-1, 0, 1))
    cnt = sum(c[1 + di: 1 + di + rows, 1 + dj: 1 + dj + cols] for di in (-1, 0, 1) for dj in (-1, 0, 1))
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(valid, tot / cnt, np.nan)


def _cell_mean(a: np.ndarray | None, ci: np.ndarray, cj: np.ndarray, scale: float = 1.0, nd: int = 3) -> float | None:
    if a is None:
        return None
    v = a[ci, cj]
    v = v[np.isfinite(v)]
    return round(float(v.mean()) * scale, nd) if v.size else None


def _explain(res: ScoreResult, ci: np.ndarray, cj: np.ndarray) -> dict:
    return {
        "temp_front": _cell_mean(res.n_sst, ci, cj),
        "plankton_front": _cell_mean(res.n_chl, ci, cj),
        "plankton_level": _cell_mean(res.chl_level, ci, cj),
        "temp_change_c_per_10km": _cell_mean(res.sst_front, ci, cj, scale=10.0, nd=2),
    }


def extract_zones(res: ScoreResult, sst: np.ndarray, chl: np.ndarray, grid: Grid, cfg: ScoringConfig) -> list[Zone]:
    """Greedy non-maximum suppression on the smoothed score.

    Each zone is a compact box (default 3x3 cells, ~33 km) around a hotspot, so a fisher gets a
    concrete destination instead of a coastline-long strip.
    """
    s = res.score
    finite = s[np.isfinite(s)]
    if finite.size == 0:
        return []
    seed_thr = max(float(np.percentile(finite, cfg.zone_percentile)), cfg.zone_min_score)
    member_thr = float(np.percentile(finite, cfg.zone_member_percentile))
    sm = smooth3(s)
    with np.errstate(invalid="ignore"):
        ii, jj = np.nonzero(np.isfinite(sm) & (sm >= seed_thr))
    order = np.argsort(-sm[ii, jj], kind="stable")
    area = grid.cell_area_km2()
    rows, cols = s.shape
    r, sep = cfg.zone_radius_cells, cfg.zone_min_separation_cells
    centres: list[tuple[int, int]] = []
    zones: list[Zone] = []
    for k in order:
        i, j = int(ii[k]), int(jj[k])
        if any(max(abs(i - a), abs(j - b)) < sep for a, b in centres):
            continue
        cells = [(a, b) for a in range(max(i - r, 0), min(i + r + 1, rows))
                 for b in range(max(j - r, 0), min(j + r + 1, cols))
                 if np.isfinite(s[a, b]) and s[a, b] >= member_thr]
        if len(cells) < cfg.zone_min_cells:
            continue
        centres.append((i, j))
        ci, cj = np.array(cells).T
        w = s[ci, cj]
        chl_vals = chl[ci, cj]
        chl_vals = chl_vals[np.isfinite(chl_vals)]
        zones.append(Zone(
            zone_id="",
            cells=[(int(a), int(b)) for a, b in cells],
            lat=float(np.average(grid.lats[ci], weights=w)),
            lon=float(np.average(grid.lons[cj], weights=w)),
            area_km2=float(area[ci, cj].sum()),
            score=float(w.mean()),
            sst_c=float(np.nanmean(sst[ci, cj])),
            chl_mg_m3=float(np.median(chl_vals)) if chl_vals.size else None,
            confidence="high" if (res.confidence[ci, cj] == 2).mean() >= 0.5 else "medium",
            why=_explain(res, ci, cj),
        ))
        if len(zones) >= cfg.max_zones:
            break
    for n, z in enumerate(zones, 1):
        z.zone_id = f"Z{n:02d}"
    return zones
