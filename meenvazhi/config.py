"""Static configuration: study region, data sources, harbours and scoring weights.

Every tunable number lives here so it is reviewable in one place. Values marked
ASSUMPTION are engineering choices for this project, not official PFZ parameters.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Dataset:
    erddap_id: str
    variable: str
    has_altitude: bool  # chlorophyll grids carry a dummy altitude=0 dimension
    lat_descending: bool  # ERDDAP requires (high):(low) when the axis is stored descending
    stride: int  # take every n-th native pixel to keep downloads small


ERDDAP_BASE = "https://coastwatch.noaa.gov/erddap/griddap"

# NOAA CoastWatch blended day+night SST analysis, 0.05 deg, daily, gap-free (land = NaN).
SST = Dataset("noaacwBLENDEDsstDNDaily", "analysed_sst", has_altitude=False, lat_descending=False, stride=1)
# NOAA-20 VIIRS chlorophyll-a, ~0.0375 deg (~4 km), daily, cloud gaps = NaN.
CHL = Dataset("noaacwN20VIIRSchlaDaily", "chlor_a", has_altitude=True, lat_descending=True, stride=2)


@dataclass(frozen=True)
class Harbour:
    name: str
    state: str  # state / province / country label shown to users
    lat: float
    lon: float


@dataclass(frozen=True)
class Region:
    name: str
    lat_min: float
    lat_max: float
    lon_min: float
    lon_max: float
    grid_res_deg: float = 0.1  # common analysis grid (~11 km)
    id: str = "custom"
    harbours: tuple[Harbour, ...] = ()
    # Seasonal closure shown as a banner: {"start": "MM-DD", "end": "MM-DD", "note": ...}; None if not configured.
    fishing_ban: dict | None = None
    currency: str = ""  # symbol for the fuel-cost estimate; empty = show litres only
    # (label, phone number) pairs shown in the emergency footer; VHF channel 16 is always shown.
    emergency: tuple[tuple[str, str], ...] = ()
    authority: tuple[str, str] | None = None  # (name, url) of the official advisory / ocean-state service


# Harbour coordinates are approximate (good to ~1-2 km) and for demonstration only.
# Seasonal-ban windows are the commonly published ones; the site tells users to check local notifications.
INDIA_SW = Region(
    "India: Kerala and Karnataka coast", 8.0, 15.6, 71.5, 77.5, id="india-southwest",
    harbours=(
        Harbour("Karwar", "Karnataka, India", 14.805, 74.124),
        Harbour("Bhatkal", "Karnataka, India", 13.985, 74.556),
        Harbour("Malpe", "Karnataka, India", 13.350, 74.704),
        Harbour("Mangaluru", "Karnataka, India", 12.864, 74.837),
        Harbour("Beypore", "Kerala, India", 11.170, 75.806),
        Harbour("Kochi (Thoppumpady)", "Kerala, India", 9.940, 76.260),
        Harbour("Neendakara", "Kerala, India", 8.937, 76.540),
        Harbour("Vizhinjam", "Kerala, India", 8.379, 76.989),
    ),
    fishing_ban={"start": "06-01", "end": "07-31",
                 "note": "Uniform monsoon fishing ban for mechanised boats on India's west coast (1 June to 31 July)."},
    currency="₹", emergency=(("Coast Guard", "1554"), ("Emergency", "112")),
    authority=("INCOIS", "https://incois.gov.in"),
)
INDIA_EAST = Region(
    "India: Tamil Nadu and Andhra Pradesh coast", 8.0, 18.0, 78.0, 85.0, id="india-east",
    harbours=(
        Harbour("Thoothukudi", "Tamil Nadu, India", 8.800, 78.160),
        Harbour("Nagapattinam", "Tamil Nadu, India", 10.770, 79.850),
        Harbour("Chennai (Kasimedu)", "Tamil Nadu, India", 13.120, 80.300),
        Harbour("Kakinada", "Andhra Pradesh, India", 16.940, 82.250),
        Harbour("Visakhapatnam", "Andhra Pradesh, India", 17.690, 83.290),
    ),
    fishing_ban={"start": "04-15", "end": "06-14",
                 "note": "Uniform fishing ban for mechanised boats on India's east coast (15 April to 14 June)."},
    currency="₹", emergency=(("Coast Guard", "1554"), ("Emergency", "112")),
    authority=("INCOIS", "https://incois.gov.in"),
)
PERU = Region(
    "Peru: Humboldt Current upwelling", -18.0, -4.0, -82.0, -70.5, id="peru",
    harbours=(
        Harbour("Paita", "Piura, Peru", -5.080, -81.110),
        Harbour("Chimbote", "Ancash, Peru", -9.070, -78.590),
        Harbour("Callao", "Lima, Peru", -12.050, -77.150),
    ),
    currency="S/", authority=("IMARPE", "https://www.gob.pe/imarpe"),
)
WEST_AFRICA = Region(
    "West Africa: Senegal and Mauritania upwelling", 10.0, 22.0, -20.0, -15.5, id="west-africa",
    harbours=(
        Harbour("Nouadhibou", "Mauritania", 20.920, -17.050),
        Harbour("Dakar", "Senegal", 14.680, -17.430),
    ),
)

REGIONS: dict[str, Region] = {r.id: r for r in (INDIA_SW, INDIA_EAST, PERU, WEST_AFRICA)}
SOUTHWEST_COAST = INDIA_SW  # alias
HARBOURS = INDIA_SW.harbours


@dataclass(frozen=True)
class ScoringConfig:
    # ASSUMPTION: relative weights of the three evidence layers.
    w_sst_front: float = 0.45
    w_chl_front: float = 0.25
    w_chl_level: float = 0.30
    # ASSUMPTION: chlorophyll (mg/m^3) "productive but not bloom" trapezoid on log10 scale.
    chl_low: float = 0.1
    chl_opt_low: float = 0.3
    chl_opt_high: float = 3.0
    chl_high: float = 10.0
    # ASSUMPTION: satellite chlorophyll is unreliable in turbid nearshore water (Case-2 waters),
    # and the coastline itself creates artificial gradients, so the first ring of sea cells is excluded.
    coast_buffer_cells: int = 1
    # Zone extraction: compact boxes around local hotspots of the (3x3-smoothed) score.
    zone_percentile: float = 90.0  # a hotspot centre must be above this score percentile
    zone_member_percentile: float = 75.0  # cells inside the box must be above this percentile
    zone_min_score: float = 0.45
    zone_radius_cells: int = 1  # 1 -> 3x3 cells (~33 km box at 0.1 deg)
    zone_min_separation_cells: int = 4  # hotspot centres at least ~44 km apart
    zone_min_cells: int = 3
    max_zones: int = 15


@dataclass(frozen=True)
class AdvisoryConfig:
    max_range_km: float = 120.0  # ASSUMPTION: practical one-day range for mechanised boats
    zones_per_harbour: int = 3
    # ASSUMPTION: ranking utility = score * (1 - distance_penalty * km / max_range_km).
    # A zone at the edge of range must score ~1.7x higher than one at the harbour mouth to rank above it.
    distance_penalty: float = 0.4


@dataclass(frozen=True)
class QualityConfig:
    max_sst_age_days: int = 4
    max_chl_age_days: int = 5
    min_chl_coverage: float = 0.25  # share of sea cells with a valid chlorophyll composite
    sst_range: tuple[float, float] = (15.0, 35.0)
    chl_range: tuple[float, float] = (0.01, 100.0)


@dataclass(frozen=True)
class Settings:
    region: Region = SOUTHWEST_COAST
    chl_composite_days: int = 8
    sst_days: int = 3
    scoring: ScoringConfig = field(default_factory=ScoringConfig)
    advisory: AdvisoryConfig = field(default_factory=AdvisoryConfig)
    quality: QualityConfig = field(default_factory=QualityConfig)
