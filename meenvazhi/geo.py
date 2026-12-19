"""Great-circle distance, bearing and compass direction (what a fisher actually navigates by)."""
from __future__ import annotations

import math

EARTH_RADIUS_KM = 6371.0088
KM_PER_NAUTICAL_MILE = 1.852
COMPASS_16 = ("N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
              "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW")


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def initial_bearing_deg(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Bearing to steer from point 1 towards point 2, degrees clockwise from true north."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dl = math.radians(lon2 - lon1)
    x = math.sin(dl) * math.cos(p2)
    y = math.cos(p1) * math.sin(p2) - math.sin(p1) * math.cos(p2) * math.cos(dl)
    return (math.degrees(math.atan2(x, y)) + 360.0) % 360.0


def compass_point(bearing_deg: float) -> str:
    return COMPASS_16[int((bearing_deg % 360) / 22.5 + 0.5) % 16]


def to_nautical_miles(km: float) -> float:
    return km / KM_PER_NAUTICAL_MILE


def format_latlon(lat: float, lon: float) -> str:
    """12.345, 74.1 -> 12°20.7'N 74°06.0'E (degrees + decimal minutes, as on a marine GPS)."""
    def part(v: float, pos: str, neg: str) -> str:
        h = pos if v >= 0 else neg
        v = abs(v)
        d = int(v)
        m = (v - d) * 60
        if round(m, 1) >= 60:
            d, m = d + 1, 0.0
        return f"{d}°{m:04.1f}'{h}"
    return f"{part(lat, 'N', 'S')} {part(lon, 'E', 'W')}"
