"""Extract layer.

* World Bank WDI API (live, paginated, with retries) -> falls back to a committed snapshot
  so the pipeline is reproducible offline and in CI.
* Stats SA QLFS quarterly rates -> curated seed CSV (Stats SA publishes these in PDF/Excel
  releases with no stable API, so they are transcribed with a source column per row).
"""
from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from . import config

log = logging.getLogger(__name__)


class ExtractError(RuntimeError):
    pass


def _get_json(url: str, params: dict, retries: int = 3, backoff: float = 1.5, session=None) -> list:
    session = session or requests.Session()
    last_exc: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            resp = session.get(url, params=params, timeout=30)
            resp.raise_for_status()
            payload = resp.json()
            # WDI returns [meta, data]; an error returns [{"message": [...]}]
            if not isinstance(payload, list) or len(payload) < 2:
                raise ExtractError(f"Unexpected payload from {url}: {str(payload)[:200]}")
            return payload
        except (requests.RequestException, ValueError, ExtractError) as exc:
            last_exc = exc
            log.warning("Attempt %s/%s failed for %s: %s", attempt, retries, url, exc)
            if attempt < retries:
                time.sleep(backoff**attempt)
    raise ExtractError(f"Giving up on {url}") from last_exc


def fetch_indicator(indicator_id: str, country: str = config.COUNTRY_ISO3, session=None) -> list[dict]:
    """Fetch every page of one WDI indicator and return normalised records."""
    url = f"{config.WORLD_BANK_BASE_URL}/country/{country}/indicator/{indicator_id}"
    page, pages, records = 1, 1, []
    while page <= pages:
        meta, data = _get_json(url, {"format": "json", "per_page": 100, "page": page}, session=session)[:2]
        pages = int(meta.get("pages", 1))
        for row in data or []:
            if row.get("value") is None:
                continue
            records.append(
                {
                    "indicator_id": row["indicator"]["id"],
                    "country_iso3": row.get("countryiso3code") or country,
                    "year": int(row["date"]),
                    "value": float(row["value"]),
                }
            )
        page += 1
    return records


def extract_world_bank(offline: bool = False, session=None) -> tuple[pd.DataFrame, str]:
    """Return (dataframe, source_label). Uses live API unless offline or unreachable."""
    if not offline:
        try:
            records: list[dict] = []
            for ind in config.INDICATOR_IDS:
                log.info("Fetching %s from World Bank API", ind)
                records.extend(fetch_indicator(ind, session=session))
            if not records:
                raise ExtractError("World Bank API returned no observations")
            _write_raw(records, "worldbank")
            return pd.DataFrame(records), "worldbank_api_live"
        except ExtractError as exc:
            log.warning("Live extract failed (%s); falling back to snapshot", exc)

    snap = json.loads((config.SEED_DIR / "worldbank_snapshot.json").read_text())
    return pd.DataFrame(snap["records"]), f"worldbank_snapshot_{snap['snapshot_taken']}"


def extract_qlfs() -> tuple[pd.DataFrame, str]:
    df = pd.read_csv(config.SEED_DIR / "qlfs_quarterly_rates.csv")
    return df, "statssa_qlfs_seed"


def _write_raw(records: list[dict], name: str) -> Path:
    """Persist the untouched API response as a timestamped landing file (data lake 'raw' zone)."""
    config.RAW_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = config.RAW_DIR / f"{name}_{ts}.json"
    path.write_text(json.dumps(records))
    return path
