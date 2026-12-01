"""Central configuration: paths, indicators and pipeline settings."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
SEED_DIR = DATA_DIR / "seed"
RAW_DIR = DATA_DIR / "raw"
WAREHOUSE_PATH = Path(os.getenv("WAREHOUSE_PATH", DATA_DIR / "warehouse.duckdb"))
REPORTS_DIR = PROJECT_ROOT / "reports"
FIGURES_DIR = REPORTS_DIR / "figures"
DBT_DIR = PROJECT_ROOT / "dbt"

COUNTRY_ISO3 = "ZAF"
WORLD_BANK_BASE_URL = "https://api.worldbank.org/v2"


@dataclass(frozen=True)
class Indicator:
    id: str
    short_name: str
    description: str
    unit: str = "percent"


INDICATORS: tuple[Indicator, ...] = (
    Indicator("NY.GDP.MKTP.KD.ZG", "gdp_growth", "Real GDP growth (annual %)"),
    Indicator(
        "SL.UEM.ADVN.ZS",
        "unemp_advanced_edu",
        "Unemployment with advanced (tertiary) education, % of that labour force",
    ),
    Indicator(
        "SL.UEM.INTM.ZS",
        "unemp_intermediate_edu",
        "Unemployment with intermediate education, % of that labour force",
    ),
    Indicator(
        "SL.UEM.BASC.ZS",
        "unemp_basic_edu",
        "Unemployment with basic education, % of that labour force",
    ),
    Indicator("SL.UEM.TOTL.ZS", "unemp_total", "Unemployment, total (% of labour force, ILO modelled)"),
    Indicator("SL.UEM.1524.ZS", "unemp_youth_15_24", "Youth unemployment 15-24 (% , ILO modelled)"),
)

INDICATOR_IDS = tuple(i.id for i in INDICATORS)

# Plausibility bounds used by data-quality checks (percent).
VALUE_BOUNDS = {
    "NY.GDP.MKTP.KD.ZG": (-20.0, 20.0),
    "default": (0.0, 100.0),
}

START_YEAR = int(os.getenv("START_YEAR", 1991))
