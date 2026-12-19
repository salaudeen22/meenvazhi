# MeenVazhi: Satellite-based Potential Fishing Zone advisories for small-scale fishers

**Live site:** https://salaudeen22.github.io/meenvazhi/ (rebuilt automatically twice a day)

MeenVazhi turns free satellite data into a daily, phone-friendly answer to two questions a fisher asks
before leaving the harbour: **where are fish likely to be today, and is it safe to go there?**

> Independent open-source project. Not an official government service. In India, official PFZ
> advisories are issued by INCOIS (Ministry of Earth Sciences); always follow official advisories and weather warnings.

![Potential fishing zones, Kerala and Karnataka coast](docs/sample-map.png)

---

## 1. Problem statement

*Written in the style of a public-sector / hackathon problem statement.*

| | |
|---|---|
| **Title** | Satellite-based Potential Fishing Zone (PFZ) advisory with sea-safety information, delivered to small-scale fishers in their own language |
| **Domain** | Fisheries · Blue Economy · Earth Observation · Disaster safety |
| **Relevant programmes** | INCOIS PFZ advisory service; fisheries development and fisher-safety schemes (e.g. PM Matsya Sampada Yojana) |
| **Users** | Small-scale and mechanised-boat fishers; fisheries department officers; cooperative societies |

**Background.** Fish such as sardine and mackerel gather where warm and cool water meet (thermal fronts)
and where plankton is plentiful (high chlorophyll). Both are visible from satellites every day.
Countries such as India already publish PFZ advisories built on this principle.

**Problem.**
1. Small boats burn a large share of trip earnings on fuel while *searching* for fish.
2. Advisories are often text bulletins (latitude, longitude, depth) that are hard to act on at a harbour at 4 a.m.,
   on a basic Android phone, with patchy network and sometimes limited literacy.
3. Fishing-zone information and sea-safety information (waves, wind) arrive from different sources,
   so a fisher may head for a "good" zone on a dangerous day.
4. Most tools are region-specific; the same open approach could serve fishers worldwide.

**Objective.** Build an automated, low-cost, open system that:
- ingests satellite sea-surface temperature and chlorophyll daily;
- detects likely fishing zones and explains the reasoning;
- tells each harbour (or the fisher's own GPS position) **distance, compass direction, GPS position**
  and **today's and tomorrow's sea state** for the best nearby zones;
- works on low-end phones, offline, in local languages, with voice;
- runs at near-zero cost and is easy for any coastal state or country to adopt.

**Success measures.** Advisory published every day without manual work. Under 3 seconds for a fisher to see
"where and is it safe". Works offline after the first visit. Clear data-quality and confidence signals.
Over time, validated against catch records (see roadmap).

---

## 2. What the fisher gets

| Need | Feature |
|---|---|
| Where to go | Top 3 zones per harbour: **km, nautical miles, compass point, bearing in degrees, GPS position in degrees and minutes** |
| Am I safe? | 🟢/🟠/🔴 **sea state today and tomorrow** per zone and harbour (waves, wind, gusts, rain); red card border on dangerous days |
| I'm already at sea | **📍 Use my location**: distances and directions from the phone's GPS (computed on the phone, never uploaded) |
| Somewhere else | **Tap the map** to measure from any point |
| Is it worth the fuel? | **Fuel and cost estimate** for the round trip, using the fisher's own boat speed, fuel use and diesel price (saved on the phone) |
| No network at sea | **Works offline**: the last advisory and app are cached (PWA, installable to the home screen) |
| Reading is hard | **🔊 Listen**: reads the advisory aloud (device text-to-speech); large numbers-first cards |
| Tell my crew | **Share on WhatsApp**: one tap shares a plain-text advisory |
| Language | English, Malayalam, Kannada (draft translations; native review welcome) |
| Rules and emergencies | **Seasonal fishing-ban banner** (e.g. India west coast 1 June–31 July), Coast Guard **1554**, **112**, **VHF channel 16** |
| Daylight | Sunrise and sunset at the harbour |

Regions today: **India southwest (Kerala, Karnataka)**, **India east (Tamil Nadu, Andhra Pradesh)**,
**Peru (Humboldt upwelling)** and **West Africa (Senegal, Mauritania)**. Adding a region is about 10 lines in
[`meenvazhi/config.py`](meenvazhi/config.py), because every data source is global.

---

## 3. How it works

```mermaid
flowchart LR
    A[NOAA ERDDAP<br/>blended SST, daily] --> C
    B[NOAA ERDDAP<br/>VIIRS chlorophyll-a, daily] --> C
    C[Grid to 0.1° and<br/>8-scene cloud-gap composite] --> D{Quality gate}
    D -- fail --> X[Stop: no stale or bad advisory]
    D -- pass --> E[Thermal and chlorophyll fronts<br/>habitat score 0–1]
    E --> F[Hotspot zones<br/>non-maximum suppression]
    F --> G[Per-harbour advisories<br/>distance · bearing · fuel-aware ranking]
    H[Open-Meteo<br/>waves, wind, gusts, rain] --> I[Sea-state safety]
    G --> I
    I --> J[(SQLite / PostgreSQL<br/>history)]
    I --> K[Static site + JSON + GeoJSON<br/>GitHub Pages]
```

**Scoring** (all weights in `config.py`, documented as assumptions):

- **SST front strength**: |∇SST| in °C/km, using true east-west cell width at each latitude. Weight 0.45.
- **Chlorophyll front strength**: |∇log₁₀ chl|. Weight 0.25.
- **Chlorophyll level**: a trapezoid that rewards productive water (0.3–3 mg/m³) over open ocean (<0.1) and blooms (>10). Weight 0.30.
- **Under cloud**, only the thermal front is used and the zone is marked lower confidence. The nearshore ring is
  excluded, because turbid coastal water makes satellite chlorophyll unreliable.
- **Zones** are about 33 km boxes around local score maxima, at least about 44 km apart. One giant coastline strip
  is not a usable destination.
- **Ranking** per harbour: `score × (1 − 0.4 × distance / 120 km)`. Fuel is the biggest cost, so a far zone must be
  clearly better to outrank a near one.

**Data quality gate:** SST freshness (≤4 days) and range checks block publishing. Chlorophyll freshness and
coverage only lower confidence. Out-of-range chlorophyll pixels are masked. Every check result is published in `latest.json`.

### How often the data updates

| Source | Updates | Typical delay |
|---|---|---|
| NOAA CoastWatch blended SST (`noaacwBLENDEDsstDNDaily`) | daily | ~2 days |
| NOAA-20 VIIRS chlorophyll-a (`noaacwN20VIIRSchlaDaily`) | daily (cloud gaps) | 1–3 days; 8-scene composite |
| Open-Meteo marine and weather forecast | several times a day | near real time |
| **This site** | **twice a day**: 00:30 UTC (06:00 IST, before boats leave) and 09:30 UTC (15:00 IST, refreshes sea state) | |

---

## 4. Run it

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
python -m meenvazhi run --out site --db sqlite:///data/meenvazhi.db      # all regions, live data (~2 min)
python -m meenvazhi run --region peru --out site                        # one region
python -m http.server -d site 8000                                   # open http://localhost:8000
pytest -q                                                            # offline tests (fake ERDDAP)
```

PostgreSQL: `--db postgresql://user:pass@host/db` (or `MEENVAZHI_DB_URL`). Loads are idempotent per region and day.
Airflow: [`dags/meenvazhi_daily.py`](dags/meenvazhi_daily.py) runs each region as its own task.
Docker: `docker compose up` starts PostgreSQL and runs the pipeline into it.

**Automation:** [`.github/workflows/publish.yml`](.github/workflows/publish.yml) runs the pipeline on schedule and
deploys to GitHub Pages. No server, no API keys, no cost. [`ci.yml`](.github/workflows/ci.yml) runs the tests,
including a PostgreSQL integration test.

## 5. Project layout

```
meenvazhi/
  config.py     regions, harbours, data sources, every tunable weight
  erddap.py     NOAA ERDDAP griddap client (retries, CSV parsing)
  grid.py       regridding, cloud-gap composites, cell areas
  analysis.py   gradients, habitat score, coastal mask, hotspot zones
  quality.py    data-quality gate
  marine.py     waves, wind, gusts, rain to safe / caution / danger; sunrise and sunset
  advisory.py   distance, bearing, compass, fuel-aware ranking, advisory text
  geo.py        haversine, bearings, degrees-and-minutes for marine GPS
  storage.py    SQLite / PostgreSQL persistence
  render.py     GeoJSON, raster overlays, static map, site assembly
  pipeline.py   end-to-end run
  web/          static PWA (Leaflet, offline service worker, i18n, voice)
dags/           Airflow DAG
tests/          unit and end-to-end tests (no network)
```

## 6. Limitations (read before relying on it)

- Fronts and chlorophyll indicate **favourable conditions, not confirmed fish**. No catch data is used yet.
- No bathymetry, marine protected areas, EEZ / maritime boundaries or traffic separation schemes yet.
- Sea-state labels use fixed, conservative thresholds on model forecasts. They are **not official warnings**.
- Harbour coordinates are approximate. Translations are drafts that need native-speaker review.

## 7. Roadmap

- Validate zones against catch logs from cooperatives (hit rate and fuel saved).
- Bathymetry (GEBCO) and depth in each advisory; mask protected areas and EEZ boundaries.
- More languages (Tamil, Telugu, Marathi, Bengali, Spanish, French, Wolof) and voice in local languages.
- SMS / IVR delivery for feature phones; per-species temperature preferences.
- Ocean-current and upwelling indices; machine-learned weights once catch data is available.

## 8. Data credits

NOAA CoastWatch / NESDIS (VIIRS chlorophyll-a, blended SST) via ERDDAP · Open-Meteo (marine and weather forecast, CC BY 4.0)
· © OpenStreetMap contributors · Leaflet.

## License

MIT. See [LICENSE](LICENSE).
