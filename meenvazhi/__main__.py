"""CLI: python -m meenvazhi run --out site --db sqlite:///data/meenvazhi.db"""
from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

from .config import REGIONS, Settings
from .pipeline import run


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="meenvazhi", description="Satellite-based potential fishing zone advisories")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="download today's satellite data and publish advisories")
    r.add_argument("--out", type=Path, default=Path("site"), help="folder for the static website")
    r.add_argument("--db", default=os.environ.get("MEENVAZHI_DB_URL"),
                   help="sqlite:///file.db or postgresql://... (default: $MEENVAZHI_DB_URL, or no database)")
    r.add_argument("--region", default="all", choices=["all", *REGIONS], help="region id or 'all' (default)")
    r.add_argument("-v", "--verbose", action="store_true")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if a.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    failed = []
    if a.cmd == "run":
        for rid in (REGIONS if a.region == "all" else [a.region]):
            try:
                payload = run(a.out, a.db, Settings(region=REGIONS[rid]))
                print(f"{rid}: {payload['zones_count']} zones, {len(payload['advisories'])} advisories")
            except Exception as exc:  # one region failing must not take the others down
                logging.getLogger("meenvazhi").exception("region %s failed", rid)
                failed.append(f"{rid}: {exc}")
        print(f"site -> {a.out}/index.html")
    if failed:
        print("FAILED regions:\n  " + "\n  ".join(failed), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
