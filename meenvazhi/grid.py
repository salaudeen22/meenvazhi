"""Put point observations onto a common regular lat/lon grid."""
from __future__ import annotations

import warnings
from dataclasses import dataclass
from datetime import date

import numpy as np

from .config import Region
from .erddap import Observations

KM_PER_DEG = 111.32


@dataclass(frozen=True)
class Grid:
    lats: np.ndarray  # cell-centre latitudes, ascending (rows)
    lons: np.ndarray  # cell-centre longitudes, ascending (cols)
    res: float

    @classmethod
    def for_region(cls, region: Region) -> Grid:
        r = region.grid_res_deg
        lats = np.round(np.arange(region.lat_min + r / 2, region.lat_max, r), 6)
        lons = np.round(np.arange(region.lon_min + r / 2, region.lon_max, r), 6)
        return cls(lats, lons, r)

    @property
    def shape(self) -> tuple[int, int]:
        return len(self.lats), len(self.lons)

    def cell_area_km2(self) -> np.ndarray:
        """Area of every cell (rows shrink towards the poles)."""
        h = self.res * KM_PER_DEG
        w = self.res * KM_PER_DEG * np.cos(np.radians(self.lats))
        return np.repeat((h * w)[:, None], len(self.lons), axis=1)

    def block_mean(self, points: list[tuple[float, float, float]]) -> np.ndarray:
        """Average all points falling in each cell; empty cells are NaN."""
        total = np.zeros(self.shape)
        count = np.zeros(self.shape)
        if points:
            arr = np.asarray(points, dtype=float)
            i = np.floor((arr[:, 0] - (self.lats[0] - self.res / 2)) / self.res).astype(int)
            j = np.floor((arr[:, 1] - (self.lons[0] - self.res / 2)) / self.res).astype(int)
            ok = (i >= 0) & (i < self.shape[0]) & (j >= 0) & (j < self.shape[1]) & np.isfinite(arr[:, 2])
            np.add.at(total, (i[ok], j[ok]), arr[ok, 2])
            np.add.at(count, (i[ok], j[ok]), 1)
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(count > 0, total / np.maximum(count, 1), np.nan)


def composite(grid: Grid, obs: Observations, days: list[date] | None = None, how: str = "median") -> np.ndarray:
    """Per-cell median (or mean) across days, ignoring cloud gaps."""
    days = days if days is not None else obs.days
    if not days:
        return np.full(grid.shape, np.nan)
    stack = np.stack([grid.block_mean(obs.by_day.get(d, [])) for d in days])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)  # all-NaN cells stay NaN
        return np.nanmedian(stack, axis=0) if how == "median" else np.nanmean(stack, axis=0)
