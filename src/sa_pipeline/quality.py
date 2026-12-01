"""Pre-load data-quality gate. Fails fast before bad data reaches the warehouse."""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from . import config


@dataclass
class QualityReport:
    failures: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.failures


def check_world_bank(df: pd.DataFrame) -> QualityReport:
    rep = QualityReport()
    required = {"indicator_id", "country_iso3", "year", "value"}
    missing = required - set(df.columns)
    if missing:
        rep.failures.append(f"missing columns: {sorted(missing)}")
        return rep

    dupes = df.duplicated(["indicator_id", "country_iso3", "year"]).sum()
    if dupes:
        rep.failures.append(f"{dupes} duplicate (indicator, country, year) rows")

    absent = set(config.INDICATOR_IDS) - set(df["indicator_id"])
    if absent:
        rep.failures.append(f"indicators with no data: {sorted(absent)}")

    if df["value"].isna().any():
        rep.failures.append("null values present after extraction")

    for ind, grp in df.groupby("indicator_id"):
        lo, hi = config.VALUE_BOUNDS.get(ind, config.VALUE_BOUNDS["default"])
        bad = grp[(grp["value"] < lo) | (grp["value"] > hi)]
        if len(bad):
            rep.failures.append(f"{ind}: {len(bad)} values outside [{lo}, {hi}]")
        # Freshness: warn if the latest observation is old.
        if grp["year"].max() < pd.Timestamp.now().year - 3:
            rep.warnings.append(f"{ind}: latest year is {grp['year'].max()}")
    return rep


def check_qlfs(df: pd.DataFrame) -> QualityReport:
    rep = QualityReport()
    if not df["period"].str.fullmatch(r"\d{4}Q[1-4]").all():
        rep.failures.append("period must look like 2024Q1")
    if df["period"].duplicated().any():
        rep.failures.append("duplicate periods")
    for col in ("official_unemployment_rate", "graduate_unemployment_rate"):
        s = df[col].dropna()
        if ((s < 0) | (s > 100)).any():
            rep.failures.append(f"{col} outside 0-100")
    both = df.dropna(subset=["graduate_unemployment_rate"])
    if (both["graduate_unemployment_rate"] >= both["official_unemployment_rate"]).any():
        rep.warnings.append("graduate rate >= official rate in some quarter (unexpected for SA)")
    n_missing = df["graduate_unemployment_rate"].isna().sum()
    if n_missing:
        rep.warnings.append(f"{n_missing} quarter(s) without a graduate rate (kept as NULL)")
    return rep
