"""Download satellite grids from a NOAA ERDDAP server (griddap CSV, no API key)."""
from __future__ import annotations

import csv
import io
import logging
import time
import urllib.error
import urllib.request
from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime

from .config import ERDDAP_BASE, Dataset, Region

log = logging.getLogger(__name__)

HttpGet = Callable[[str], str]


@dataclass
class Observations:
    """Point observations for one variable, grouped by day."""

    variable: str
    by_day: dict[date, list[tuple[float, float, float]]]  # day -> [(lat, lon, value)]

    @property
    def days(self) -> list[date]:
        return sorted(self.by_day)


def build_url(ds: Dataset, region: Region, days: int, base: str = ERDDAP_BASE) -> str:
    """griddap query for the last `days` time steps over `region`."""
    if days < 1:
        raise ValueError("days must be >= 1")
    # ERDDAP index arithmetic is written without parentheses: [last-7:1:last]
    t = f"[last-{days - 1}:1:last]" if days > 1 else "[last]"
    alt = "[(0.0)]" if ds.has_altitude else ""
    lat = (f"[({region.lat_max}):{ds.stride}:({region.lat_min})]" if ds.lat_descending
           else f"[({region.lat_min}):{ds.stride}:({region.lat_max})]")
    lon = f"[({region.lon_min}):{ds.stride}:({region.lon_max})]"
    query = f"{ds.variable}{t}{alt}{lat}{lon}"
    return f"{base}/{ds.erddap_id}.csv?" + urllib.request.quote(query, safe="():,.-_")


def http_get(url: str, retries: int = 4, timeout: int = 120) -> str:
    delay = 5.0
    for attempt in range(1, retries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "meenvazhi/0.1 (open-source research)"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read().decode("utf-8")
        except (urllib.error.URLError, TimeoutError) as exc:
            if attempt == retries:
                raise
            log.warning("ERDDAP request failed (%s), retry %d/%d in %.0fs", exc, attempt, retries, delay)
            time.sleep(delay)
            delay *= 2
    raise RuntimeError("unreachable")


def parse_csv(text: str, variable: str) -> Observations:
    """Parse griddap CSV (row 1 = names, row 2 = units). NaN cells are dropped."""
    reader = csv.reader(io.StringIO(text))
    header = next(reader)
    next(reader, None)  # units row
    try:
        i_t, i_lat, i_lon, i_v = (header.index(c) for c in ("time", "latitude", "longitude", variable))
    except ValueError as exc:
        raise ValueError(f"unexpected ERDDAP columns {header}") from exc
    by_day: dict[date, list[tuple[float, float, float]]] = defaultdict(list)
    for row in reader:
        if not row or row[i_v] in ("", "NaN"):
            continue
        day = datetime.fromisoformat(row[i_t]).date()
        by_day[day].append((float(row[i_lat]), float(row[i_lon]), float(row[i_v])))
    return Observations(variable, dict(by_day))


def fetch(ds: Dataset, region: Region, days: int, get: HttpGet = http_get) -> Observations:
    url = build_url(ds, region, days)
    log.info("GET %s", url)
    return parse_csv(get(url), ds.variable)
