"""Data-quality gate: decide whether today's advisory can be published, and how confidently."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import date

import numpy as np

from .config import QualityConfig


@dataclass
class Check:
    name: str
    passed: bool
    severity: str  # "error" blocks publishing, "warn" lowers confidence
    detail: str


@dataclass
class QualityReport:
    checks: list[Check] = field(default_factory=list)

    @property
    def publishable(self) -> bool:
        return all(c.passed for c in self.checks if c.severity == "error")

    @property
    def warnings(self) -> list[Check]:
        return [c for c in self.checks if c.severity == "warn" and not c.passed]

    def to_dicts(self) -> list[dict]:
        return [asdict(c) for c in self.checks]


def run_checks(sst: np.ndarray, chl: np.ndarray, sst_day: date | None, chl_last_day: date | None,
               today: date, cfg: QualityConfig) -> QualityReport:
    rep = QualityReport()
    sea = np.isfinite(sst)
    n_sea = int(sea.sum())

    rep.checks.append(Check("sst_present", n_sea > 0, "error", f"{n_sea} sea cells with SST"))

    if sst_day is None:
        rep.checks.append(Check("sst_fresh", False, "error", "no SST day available"))
    else:
        age = (today - sst_day).days
        rep.checks.append(Check("sst_fresh", age <= cfg.max_sst_age_days, "error",
                                f"latest SST {sst_day} is {age} day(s) old (limit {cfg.max_sst_age_days})"))

    if chl_last_day is None:
        rep.checks.append(Check("chl_fresh", False, "warn", "no chlorophyll scene in composite window"))
    else:
        age = (today - chl_last_day).days
        rep.checks.append(Check("chl_fresh", age <= cfg.max_chl_age_days, "warn",
                                f"latest chlorophyll {chl_last_day} is {age} day(s) old (limit {cfg.max_chl_age_days})"))

    coverage = float((np.isfinite(chl) & sea).sum() / n_sea) if n_sea else 0.0
    rep.checks.append(Check("chl_coverage", coverage >= cfg.min_chl_coverage, "warn",
                            f"{coverage:.0%} of sea cells have chlorophyll after compositing "
                            f"(cloud gaps; need >= {cfg.min_chl_coverage:.0%})"))

    lo, hi = cfg.sst_range
    bad_sst = int(((sst < lo) | (sst > hi))[sea].sum())
    rep.checks.append(Check("sst_range", bad_sst == 0, "error", f"{bad_sst} SST cells outside {lo}-{hi} degC"))

    lo, hi = cfg.chl_range
    finite_chl = np.isfinite(chl)
    bad_chl = int(((chl < lo) | (chl > hi))[finite_chl].sum())
    rep.checks.append(Check("chl_range", bad_chl == 0, "warn",
                            f"{bad_chl} chlorophyll cells outside {lo}-{hi} mg/m3"))
    return rep
