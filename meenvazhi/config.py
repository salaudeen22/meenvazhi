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
    # (label, phone number) pairs shown in the emergency footer; VHF channel 16 is always shown.
    emergency: tuple[tuple[str, str], ...] = ()
    authority: tuple[str, str] | None = None  # (name, url) of the official advisory / ocean-state service
    group: str = ""  # continent / ocean basin, used to group the region picker


# Harbour coordinates are approximate (good to ~1-2 km) and for demonstration only.
# Seasonal-ban windows are the commonly published ones; the site tells users to check local notifications.
INDIA_SW = Region(
    "India: Kerala and Karnataka coast", 8.0, 15.6, 71.5, 77.5, id="india-southwest", group="South Asia",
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
    emergency=(("Coast Guard", "1554"), ("Emergency", "112")),
    authority=("INCOIS", "https://incois.gov.in"),
)
INDIA_EAST = Region(
    "India: Tamil Nadu and Andhra Pradesh coast", 8.0, 18.0, 78.0, 85.0, id="india-east", group="South Asia",
    harbours=(
        Harbour("Thoothukudi", "Tamil Nadu, India", 8.800, 78.160),
        Harbour("Nagapattinam", "Tamil Nadu, India", 10.770, 79.850),
        Harbour("Chennai (Kasimedu)", "Tamil Nadu, India", 13.120, 80.300),
        Harbour("Kakinada", "Andhra Pradesh, India", 16.940, 82.250),
        Harbour("Visakhapatnam", "Andhra Pradesh, India", 17.690, 83.290),
    ),
    fishing_ban={"start": "04-15", "end": "06-14",
                 "note": "Uniform fishing ban for mechanised boats on India's east coast (15 April to 14 June)."},
    emergency=(("Coast Guard", "1554"), ("Emergency", "112")),
    authority=("INCOIS", "https://incois.gov.in"),
)
PERU = Region(
    "Peru: Humboldt Current upwelling", -18.0, -4.0, -82.0, -70.5, id="peru", group="Americas",
    harbours=(
        Harbour("Paita", "Piura, Peru", -5.080, -81.110),
        Harbour("Chimbote", "Ancash, Peru", -9.070, -78.590),
        Harbour("Callao", "Lima, Peru", -12.050, -77.150),
    ),
    authority=("IMARPE", "https://www.gob.pe/imarpe"),
)
WEST_AFRICA = Region(
    "West Africa: Senegal and Mauritania upwelling", 10.0, 22.0, -20.0, -15.5, id="west-africa", group="Africa",
    harbours=(
        Harbour("Nouadhibou", "Mauritania", 20.920, -17.050),
        Harbour("Dakar", "Senegal", 14.680, -17.430),
    ),
)

H = Harbour
# --- Worldwide coverage. Boxes are kept to ~10 x 10 degrees so each region downloads in seconds.
# Emergency numbers are national lines (general or maritime) and must be confirmed locally; VHF 16 is always shown.
WORLD = (
    Region("India: Gujarat and Maharashtra coast", 15.5, 23.5, 66.0, 73.5, id="india-northwest", group="South Asia",
           harbours=(H("Veraval", "Gujarat, India", 20.900, 70.370), H("Porbandar", "Gujarat, India", 21.630, 69.600),
                     H("Mumbai (Sassoon Dock)", "Maharashtra, India", 18.910, 72.830),
                     H("Ratnagiri", "Maharashtra, India", 16.990, 73.280)),
           fishing_ban=INDIA_SW.fishing_ban, emergency=(("Coast Guard", "1554"), ("Emergency", "112")),
           authority=("INCOIS", "https://incois.gov.in")),
    Region("Sri Lanka", 5.5, 10.5, 78.5, 82.5, id="sri-lanka", group="South Asia",
           harbours=(H("Negombo", "Western, Sri Lanka", 7.210, 79.830), H("Beruwala", "Western, Sri Lanka", 6.470, 79.980),
                     H("Galle", "Southern, Sri Lanka", 6.030, 80.220), H("Trincomalee", "Eastern, Sri Lanka", 8.570, 81.230)),
           emergency=(("Emergency", "119"),), authority=("NARA", "https://www.nara.ac.lk")),
    Region("Bay of Bengal: Bangladesh and Myanmar", 15.0, 22.5, 87.0, 95.0, id="bay-of-bengal", group="South Asia",
           harbours=(H("Chattogram", "Bangladesh", 22.330, 91.830), H("Cox's Bazar", "Bangladesh", 21.430, 91.970),
                     H("Sittwe", "Rakhine, Myanmar", 20.150, 92.900)),
           emergency=(("Emergency (Bangladesh)", "999"),)),
    Region("Arabian Sea: Pakistan and Oman", 20.0, 25.5, 57.0, 67.5, id="arabian-sea", group="Middle East",
           harbours=(H("Karachi", "Sindh, Pakistan", 24.850, 66.990), H("Gwadar", "Balochistan, Pakistan", 25.120, 62.330),
                     H("Muscat", "Oman", 23.620, 58.590), H("Sur", "Oman", 22.570, 59.530))),
    Region("Gulf of Thailand", 6.0, 13.5, 98.0, 105.5, id="gulf-of-thailand", group="Southeast Asia",
           harbours=(H("Songkhla", "Thailand", 7.200, 100.600), H("Chumphon", "Thailand", 10.500, 99.180),
                     H("Sihanoukville", "Cambodia", 10.630, 103.500))),
    Region("Vietnam: central coast", 10.0, 17.0, 107.0, 112.0, id="vietnam-central", group="Southeast Asia",
           harbours=(H("Da Nang", "Vietnam", 16.070, 108.220), H("Quy Nhon", "Binh Dinh, Vietnam", 13.770, 109.230),
                     H("Nha Trang", "Khanh Hoa, Vietnam", 12.240, 109.200), H("Phan Thiet", "Binh Thuan, Vietnam", 10.930, 108.100))),
    Region("Philippines", 5.0, 15.0, 118.0, 127.0, id="philippines", group="Southeast Asia",
           harbours=(H("Navotas (Manila)", "Metro Manila, Philippines", 14.660, 120.940),
                     H("Iloilo", "Western Visayas, Philippines", 10.690, 122.570),
                     H("Zamboanga", "Mindanao, Philippines", 6.910, 122.070),
                     H("General Santos", "Mindanao, Philippines", 6.110, 125.170)),
           emergency=(("Emergency", "911"),), authority=("PAGASA", "https://www.pagasa.dost.gov.ph")),
    Region("Indonesia: Java, Bali and Java Sea", -9.5, -2.0, 105.0, 116.0, id="indonesia-java", group="Southeast Asia",
           harbours=(H("Jakarta (Muara Baru)", "Jakarta, Indonesia", -6.100, 106.800),
                     H("Pelabuhan Ratu", "West Java, Indonesia", -7.000, 106.550),
                     H("Pekalongan", "Central Java, Indonesia", -6.860, 109.680),
                     H("Muncar", "East Java, Indonesia", -8.430, 114.340), H("Benoa", "Bali, Indonesia", -8.750, 115.210)),
           emergency=(("Emergency", "112"),), authority=("BMKG Maritim", "https://maritim.bmkg.go.id")),
    Region("Japan: Pacific coast", 32.5, 37.5, 133.0, 142.0, id="japan-pacific", group="East Asia",
           harbours=(H("Choshi", "Chiba, Japan", 35.730, 140.830), H("Yaizu", "Shizuoka, Japan", 34.870, 138.330),
                     H("Katsuura (Kii)", "Wakayama, Japan", 33.630, 135.940), H("Tosa-Shimizu", "Kochi, Japan", 32.780, 133.050)),
           emergency=(("Japan Coast Guard", "118"),), authority=("JAFIC", "https://www.jafic.or.jp")),
    Region("Morocco: Atlantic coast", 27.0, 35.0, -14.0, -6.0, id="morocco", group="Africa",
           harbours=(H("Safi", "Morocco", 32.300, -9.240), H("Essaouira", "Morocco", 31.510, -9.770),
                     H("Agadir", "Morocco", 30.420, -9.620), H("Tan-Tan", "Morocco", 28.490, -11.330))),
    Region("Gulf of Guinea: Ghana, Togo and Benin", 3.0, 7.0, -5.0, 3.5, id="gulf-of-guinea", group="Africa",
           harbours=(H("Abidjan", "Cote d'Ivoire", 5.300, -4.010), H("Elmina", "Ghana", 5.080, -1.350),
                     H("Tema", "Ghana", 5.630, 0.010), H("Lome", "Togo", 6.130, 1.280), H("Cotonou", "Benin", 6.350, 2.430)),
           emergency=(("Emergency (Ghana)", "112"),)),
    Region("East Africa: Kenya and Tanzania", -11.0, -1.5, 38.5, 44.0, id="east-africa", group="Africa",
           harbours=(H("Malindi", "Kenya", -3.220, 40.120), H("Mombasa", "Kenya", -4.060, 39.670),
                     H("Zanzibar", "Tanzania", -6.160, 39.190), H("Dar es Salaam", "Tanzania", -6.820, 39.290),
                     H("Mtwara", "Tanzania", -10.270, 40.190)),
           emergency=(("Emergency (Kenya)", "999"),)),
    Region("Benguela: Namibia and southern Angola", -24.0, -14.0, 9.0, 15.0, id="benguela", group="Africa",
           harbours=(H("Namibe", "Angola", -15.190, 12.150), H("Tombua", "Angola", -15.800, 11.850),
                     H("Walvis Bay", "Namibia", -22.950, 14.500))),
    Region("South Africa: west coast", -35.5, -28.0, 15.0, 20.5, id="south-africa-west", group="Africa",
           harbours=(H("Lamberts Bay", "Western Cape, South Africa", -32.090, 18.310),
                     H("St Helena Bay", "Western Cape, South Africa", -32.760, 18.030),
                     H("Saldanha Bay", "Western Cape, South Africa", -33.010, 17.940),
                     H("Hout Bay", "Western Cape, South Africa", -34.050, 18.350)),
           emergency=(("Emergency", "112"),)),
    Region("Ecuador", -4.0, 2.0, -82.5, -79.0, id="ecuador", group="Americas",
           harbours=(H("Esmeraldas", "Ecuador", 0.980, -79.650), H("Manta", "Manabi, Ecuador", -0.950, -80.720),
                     H("Puerto Lopez", "Manabi, Ecuador", -1.560, -80.810), H("Santa Rosa (Salinas)", "Santa Elena, Ecuador", -2.210, -80.950)),
           emergency=(("ECU 911", "911"),)),
    Region("Chile: north", -27.0, -18.0, -74.5, -69.5, id="chile-north", group="Americas",
           harbours=(H("Arica", "Chile", -18.480, -70.320), H("Iquique", "Chile", -20.210, -70.150),
                     H("Mejillones", "Chile", -23.100, -70.450), H("Antofagasta", "Chile", -23.650, -70.400)),
           emergency=(("Maritime emergency (Armada)", "137"),), authority=("SHOA", "https://www.shoa.cl")),
    Region("Chile: central", -38.0, -30.0, -76.0, -71.0, id="chile-central", group="Americas",
           harbours=(H("Valparaiso", "Chile", -33.030, -71.630), H("San Antonio", "Chile", -33.590, -71.620),
                     H("Talcahuano", "Biobio, Chile", -36.720, -73.110)),
           emergency=(("Maritime emergency (Armada)", "137"),), authority=("SHOA", "https://www.shoa.cl")),
    Region("Mexico: Gulf of California", 22.0, 31.5, -115.0, -105.5, id="gulf-of-california", group="Americas",
           harbours=(H("San Felipe", "Baja California, Mexico", 31.030, -114.840),
                     H("Guaymas", "Sonora, Mexico", 27.920, -110.900),
                     H("La Paz", "Baja California Sur, Mexico", 24.160, -110.310),
                     H("Mazatlan", "Sinaloa, Mexico", 23.200, -106.420)),
           emergency=(("Emergency", "911"),)),
    Region("Gulf of Mexico: US coast", 25.5, 30.5, -98.0, -84.0, id="gulf-of-mexico", group="Americas",
           harbours=(H("Port Isabel", "Texas, USA", 26.070, -97.210), H("Galveston", "Texas, USA", 29.310, -94.790),
                     H("Venice", "Louisiana, USA", 29.280, -89.360), H("Biloxi", "Mississippi, USA", 30.400, -88.890)),
           emergency=(("Emergency", "911"),), authority=("NOAA NWS Marine", "https://www.weather.gov/marine")),
    Region("Brazil: northeast coast", -10.0, -2.0, -40.0, -33.5, id="brazil-northeast", group="Americas",
           harbours=(H("Fortaleza", "Ceara, Brazil", -3.720, -38.530), H("Areia Branca", "Rio Grande do Norte, Brazil", -4.950, -37.130),
                     H("Natal", "Rio Grande do Norte, Brazil", -5.780, -35.200), H("Recife", "Pernambuco, Brazil", -8.060, -34.870)),
           emergency=(("Maritime rescue (Marinha)", "185"),)),
    Region("Iberia: Atlantic coast", 36.0, 44.0, -11.0, -6.0, id="iberia-atlantic", group="Europe",
           harbours=(H("A Coruna", "Galicia, Spain", 43.370, -8.400), H("Vigo", "Galicia, Spain", 42.240, -8.720),
                     H("Peniche", "Portugal", 39.360, -9.380), H("Sines", "Portugal", 37.950, -8.870),
                     H("Portimao", "Algarve, Portugal", 37.120, -8.540)),
           emergency=(("Emergency", "112"),)),
    Region("North Sea", 51.0, 58.0, -3.0, 9.0, id="north-sea", group="Europe",
           harbours=(H("Peterhead", "Scotland, UK", 57.500, -1.780), H("Grimsby", "England, UK", 53.580, -0.070),
                     H("IJmuiden", "Netherlands", 52.460, 4.600), H("Esbjerg", "Denmark", 55.470, 8.450),
                     H("Hanstholm", "Denmark", 57.120, 8.620)),
           emergency=(("Emergency", "112"),)),
    Region("Central Mediterranean: Sicily, Malta and Tunisia", 33.0, 39.0, 9.5, 16.5, id="central-med", group="Europe",
           harbours=(H("Mazara del Vallo", "Sicily, Italy", 37.650, 12.590), H("Marsaxlokk", "Malta", 35.840, 14.540),
                     H("Lampedusa", "Italy", 35.500, 12.600), H("Sfax", "Tunisia", 34.730, 10.770)),
           emergency=(("Emergency", "112"),)),
)

REGIONS: dict[str, Region] = {r.id: r for r in (INDIA_SW, INDIA_EAST, PERU, WEST_AFRICA, *WORLD)}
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
    sst_range: tuple[float, float] = (-2.5, 36.0)  # physically possible sea-surface range, valid worldwide
    chl_range: tuple[float, float] = (0.01, 100.0)


@dataclass(frozen=True)
class Settings:
    region: Region = SOUTHWEST_COAST
    chl_composite_days: int = 8
    sst_days: int = 3
    scoring: ScoringConfig = field(default_factory=ScoringConfig)
    advisory: AdvisoryConfig = field(default_factory=AdvisoryConfig)
    quality: QualityConfig = field(default_factory=QualityConfig)
