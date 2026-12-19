"""Persist every run, zone and advisory so forecasts can later be validated against catch data.

SQLite for local runs; PostgreSQL in production (same SQL, different placeholder).
Loads are idempotent: re-running a date replaces that date's rows inside one transaction.
"""
from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from typing import Any

SCHEMA = [
    """CREATE TABLE IF NOT EXISTS pfz_runs (
        region_id     TEXT NOT NULL,
        run_date      DATE NOT NULL,
        region        TEXT NOT NULL,
        sst_date      DATE,
        chl_last_date DATE,
        chl_coverage  REAL,
        zones_count   INTEGER NOT NULL,
        publishable   BOOLEAN NOT NULL,
        quality_json  TEXT NOT NULL,
        created_at    TEXT NOT NULL,
        PRIMARY KEY (region_id, run_date)
    )""",
    """CREATE TABLE IF NOT EXISTS pfz_zones (
        region_id  TEXT NOT NULL,
        run_date   DATE NOT NULL,
        zone_id    TEXT NOT NULL,
        lat        REAL NOT NULL,
        lon        REAL NOT NULL,
        area_km2   REAL NOT NULL,
        score      REAL NOT NULL,
        sst_c      REAL,
        chl_mg_m3  REAL,
        confidence TEXT NOT NULL,
        geojson    TEXT NOT NULL,
        PRIMARY KEY (region_id, run_date, zone_id),
        FOREIGN KEY (region_id, run_date) REFERENCES pfz_runs(region_id, run_date) ON DELETE CASCADE
    )""",
    """CREATE TABLE IF NOT EXISTS pfz_advisories (
        region_id   TEXT NOT NULL,
        run_date    DATE NOT NULL,
        harbour     TEXT NOT NULL,
        rank        INTEGER NOT NULL,
        zone_id     TEXT NOT NULL,
        distance_km REAL NOT NULL,
        bearing_deg REAL NOT NULL,
        compass     TEXT NOT NULL,
        text        TEXT NOT NULL,
        PRIMARY KEY (region_id, run_date, harbour, rank),
        FOREIGN KEY (region_id, run_date) REFERENCES pfz_runs(region_id, run_date) ON DELETE CASCADE
    )""",
]


class Store:
    def __init__(self, url: str):
        """url: 'sqlite:///path.db', 'sqlite://:memory:' or a PostgreSQL DSN 'postgresql://...'."""
        self.url = url
        if url.startswith("sqlite://"):
            path = url.removeprefix("sqlite:///") if url.startswith("sqlite:///") else ":memory:"
            self.conn: Any = sqlite3.connect(path)
            self.conn.execute("PRAGMA foreign_keys = ON")
            self.ph = "?"
        elif url.startswith(("postgresql://", "postgres://")):
            import psycopg  # optional dependency

            self.conn = psycopg.connect(url)
            self.ph = "%s"
        else:
            raise ValueError(f"unsupported database url: {url}")
        self.init_schema()

    def _sql(self, sql: str) -> str:
        return sql.replace("?", self.ph)

    def init_schema(self) -> None:
        with closing(self.conn.cursor()) as cur:
            for stmt in SCHEMA:
                cur.execute(stmt)
        self.conn.commit()

    def save_run(self, run: dict, zones: list[dict], advisories: list[dict]) -> None:
        d, r = run["run_date"], run["region_id"]
        try:
            with closing(self.conn.cursor()) as cur:
                for t in ("pfz_advisories", "pfz_zones", "pfz_runs"):
                    cur.execute(self._sql(f"DELETE FROM {t} WHERE region_id = ? AND run_date = ?"), (r, d))
                cur.execute(self._sql(
                    "INSERT INTO pfz_runs (region_id, run_date, region, sst_date, chl_last_date, chl_coverage, zones_count,"
                    " publishable, quality_json, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)"),
                    (r, d, run["region"], run["sst_date"], run["chl_last_date"], run["chl_coverage"],
                     run["zones_count"], run["publishable"], json.dumps(run["quality"]), run["created_at"]))
                for z in zones:
                    cur.execute(self._sql(
                        "INSERT INTO pfz_zones (region_id, run_date, zone_id, lat, lon, area_km2, score, sst_c, chl_mg_m3,"
                        " confidence, geojson) VALUES (?,?,?,?,?,?,?,?,?,?,?)"),
                        (r, d, z["zone_id"], z["lat"], z["lon"], z["area_km2"], z["score"], z["sst_c"],
                         z["chl_mg_m3"], z["confidence"], json.dumps(z["geometry"])))
                for a in advisories:
                    cur.execute(self._sql(
                        "INSERT INTO pfz_advisories (region_id, run_date, harbour, rank, zone_id, distance_km, bearing_deg,"
                        " compass, text) VALUES (?,?,?,?,?,?,?,?,?)"),
                        (r, d, a["harbour"], a["rank"], a["zone_id"], a["distance_km"], a["bearing_deg"],
                         a["compass"], a["text"]))
            self.conn.commit()
        except Exception:
            self.conn.rollback()
            raise

    def query(self, sql: str, params: tuple = ()) -> list[dict]:
        with closing(self.conn.cursor()) as cur:
            cur.execute(self._sql(sql), params)
            cols = [c[0] for c in cur.description]
            return [dict(zip(cols, row)) for row in cur.fetchall()]

    def close(self) -> None:
        self.conn.close()
