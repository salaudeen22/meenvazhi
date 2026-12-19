"""Sea-state safety for every zone and harbour: waves, wind, gusts, rain, sunrise/sunset.

Source: Open-Meteo marine + weather forecast APIs (free, no key, many points per request).
A fishing zone is only useful if it is safe to reach, so every zone carries today's and tomorrow's
sea state. Failure here never blocks the advisory: values degrade to "unknown".
"""
from __future__ import annotations

import json
import logging
import urllib.parse
from collections.abc import Callable
from dataclasses import dataclass

from .erddap import http_get

log = logging.getLogger(__name__)

MARINE_URL = "https://marine-api.open-meteo.com/v1/marine"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
TZ = "auto"  # each point gets its own local time zone (worldwide)


@dataclass(frozen=True)
class SeaThresholds:
    # ASSUMPTION: conservative limits for small mechanised / motorised boats. Official IMD/INCOIS
    # warnings always take precedence (the website says so).
    caution_wave_m: float = 1.5
    danger_wave_m: float = 2.5
    caution_wind_kmh: float = 30.0
    danger_wind_kmh: float = 45.0
    danger_gust_kmh: float = 60.0
    caution_rain_mm_day: float = 30.0


LEVELS = ("safe", "caution", "danger")


def classify(wave_m: float | None, wind_kmh: float | None, gust_kmh: float | None, rain_mm: float | None,
             th: SeaThresholds = SeaThresholds()) -> tuple[str, list[str]]:
    """Return (level, reasons). Missing inputs are ignored; all missing -> 'unknown'."""
    if all(v is None for v in (wave_m, wind_kmh, gust_kmh)):
        return "unknown", ["no forecast available"]
    level, reasons = 0, []

    def bump(lv: int, why: str) -> None:
        nonlocal level
        level = max(level, lv)
        reasons.append(why)

    if wave_m is not None:
        if wave_m >= th.danger_wave_m:
            bump(2, f"waves up to {wave_m:.1f} m")
        elif wave_m >= th.caution_wave_m:
            bump(1, f"waves up to {wave_m:.1f} m")
    if wind_kmh is not None:
        if wind_kmh >= th.danger_wind_kmh:
            bump(2, f"wind up to {wind_kmh:.0f} km/h")
        elif wind_kmh >= th.caution_wind_kmh:
            bump(1, f"wind up to {wind_kmh:.0f} km/h")
    if gust_kmh is not None and gust_kmh >= th.danger_gust_kmh:
        bump(2, f"gusts up to {gust_kmh:.0f} km/h")
    if rain_mm is not None and rain_mm >= th.caution_rain_mm_day:
        bump(1, f"heavy rain {rain_mm:.0f} mm")
    return LEVELS[level], reasons


def _multi(url: str, params: dict, points: list[tuple[float, float]], get: Callable[[str], str]) -> list[dict]:
    q = dict(params, latitude=",".join(f"{la:.4f}" for la, _ in points),
             longitude=",".join(f"{lo:.4f}" for _, lo in points), timezone=TZ)
    data = json.loads(get(url + "?" + urllib.parse.urlencode(q, safe=",")))
    return data if isinstance(data, list) else [data]


def _daily_max(hourly: dict, var: str) -> dict[str, float | None]:
    out: dict[str, float | None] = {}
    for t, v in zip(hourly.get("time", []), hourly.get(var, [])):
        day = t[:10]
        if v is None:
            out.setdefault(day, None)
            continue
        cur = out.get(day)
        out[day] = v if cur is None else max(cur, v)
    return out


def _daily_sum(hourly: dict, var: str) -> dict[str, float]:
    out: dict[str, float] = {}
    for t, v in zip(hourly.get("time", []), hourly.get(var, [])):
        out[t[:10]] = out.get(t[:10], 0.0) + (v or 0.0)
    return out


def forecast(points: list[tuple[float, float]], days: int = 2, get: Callable[[str], str] = http_get,
             th: SeaThresholds = SeaThresholds()) -> list[dict]:
    """Per point: {"days": [{date, level, reasons, wave_m, wind_kmh, gust_kmh, rain_mm}], "sunrise", "sunset"}."""
    if not points:
        return []
    try:
        marine = _multi(MARINE_URL, {"hourly": "wave_height", "forecast_days": days}, points, get)
    except Exception as exc:  # noqa: BLE001 - degrade gracefully
        log.warning("marine forecast unavailable: %s", exc)
        marine = [{} for _ in points]
    try:
        weather = _multi(WEATHER_URL, {"hourly": "wind_speed_10m,wind_gusts_10m,precipitation",
                                       "daily": "sunrise,sunset", "forecast_days": days}, points, get)
    except Exception as exc:  # noqa: BLE001
        log.warning("weather forecast unavailable: %s", exc)
        weather = [{} for _ in points]

    out = []
    for m, w in zip(marine, weather):
        wave = _daily_max(m.get("hourly", {}), "wave_height")
        wind = _daily_max(w.get("hourly", {}), "wind_speed_10m")
        gust = _daily_max(w.get("hourly", {}), "wind_gusts_10m")
        rain = _daily_sum(w.get("hourly", {}), "precipitation")
        dates = sorted(set(wave) | set(wind))[:days]
        day_rows = []
        for d in dates:
            lvl, why = classify(wave.get(d), wind.get(d), gust.get(d), rain.get(d), th)
            day_rows.append({"date": d, "level": lvl, "reasons": why,
                             "wave_m": _r(wave.get(d), 1), "wind_kmh": _r(wind.get(d)),
                             "gust_kmh": _r(gust.get(d)), "rain_mm": _r(rain.get(d))})
        daily = w.get("daily", {})
        out.append({"days": day_rows,
                    "sunrise": (daily.get("sunrise") or [None])[0],
                    "sunset": (daily.get("sunset") or [None])[0]})
    return out


def _r(v: float | None, nd: int = 0) -> float | None:
    return None if v is None else round(v, nd)
