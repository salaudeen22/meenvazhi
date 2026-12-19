"""Turn zones into per-harbour advisories a fisher can act on: distance, direction, position."""
from __future__ import annotations

from dataclasses import asdict, dataclass

from .analysis import Zone
from .config import AdvisoryConfig, Harbour
from .geo import compass_point, format_latlon, haversine_km, initial_bearing_deg, to_nautical_miles


@dataclass
class Advisory:
    harbour: str
    state: str
    rank: int
    zone_id: str
    distance_km: float
    distance_nm: float
    bearing_deg: float
    compass: str
    position: str  # degrees + decimal minutes for a marine GPS
    lat: float
    lon: float
    area_km2: float
    score: float
    sst_c: float
    chl_mg_m3: float | None
    confidence: str

    @property
    def text(self) -> str:
        chl = f", chlorophyll {self.chl_mg_m3:.2f} mg/m³" if self.chl_mg_m3 is not None else ""
        return (f"{self.zone_id}: {self.distance_km:.0f} km ({self.distance_nm:.0f} nautical miles) "
                f"{self.compass} of {self.harbour}, bearing {self.bearing_deg:.0f}°, near {self.position}. "
                f"Sea temperature {self.sst_c:.1f}°C{chl}. Confidence: {self.confidence}.")

    def to_dict(self) -> dict:
        d = asdict(self)
        d["text"] = self.text
        return d


def utility(score: float, km: float, cfg: AdvisoryConfig) -> float:
    return score * (1 - cfg.distance_penalty * min(km / cfg.max_range_km, 1.0))


def advise(harbours: tuple[Harbour, ...] | list[Harbour], zones: list[Zone], cfg: AdvisoryConfig) -> list[Advisory]:
    out: list[Advisory] = []
    for h in harbours:
        cands = []
        for z in zones:
            km = haversine_km(h.lat, h.lon, z.lat, z.lon)
            if km <= cfg.max_range_km:
                cands.append((z, km))
        # Fuel is the fisher's biggest cost: discount far zones (see AdvisoryConfig.distance_penalty).
        cands.sort(key=lambda zk: -utility(zk[0].score, zk[1], cfg))
        for rank, (z, km) in enumerate(cands[: cfg.zones_per_harbour], 1):
            brg = initial_bearing_deg(h.lat, h.lon, z.lat, z.lon)
            out.append(Advisory(
                harbour=h.name, state=h.state, rank=rank, zone_id=z.zone_id,
                distance_km=round(km, 1), distance_nm=round(to_nautical_miles(km), 1),
                bearing_deg=round(brg, 0), compass=compass_point(brg), position=format_latlon(z.lat, z.lon),
                lat=round(z.lat, 4), lon=round(z.lon, 4), area_km2=round(z.area_km2, 0), score=round(z.score, 3),
                sst_c=round(z.sst_c, 2), chl_mg_m3=None if z.chl_mg_m3 is None else round(z.chl_mg_m3, 3),
                confidence=z.confidence,
            ))
    return out
