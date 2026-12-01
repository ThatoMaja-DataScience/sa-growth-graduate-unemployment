import pandas as pd
import pytest
import requests

from sa_pipeline import config, extract


class FakeResp:
    def __init__(self, payload, status=200):
        self.payload, self.status_code = payload, status

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(self.status_code)

    def json(self):
        return self.payload


class FakeSession:
    """Serves two pages for any indicator to exercise pagination."""

    def __init__(self):
        self.calls = []

    def get(self, url, params, timeout):
        self.calls.append((url, params["page"]))
        ind = url.rsplit("/", 1)[-1]
        rows = {
            1: [{"indicator": {"id": ind}, "countryiso3code": "ZAF", "date": "2024", "value": 1.5},
                {"indicator": {"id": ind}, "countryiso3code": "ZAF", "date": "2023", "value": None}],
            2: [{"indicator": {"id": ind}, "countryiso3code": "ZAF", "date": "2022", "value": 2.0}],
        }[params["page"]]
        return FakeResp([{"page": params["page"], "pages": 2}, rows])


class DownSession:
    def get(self, *a, **k):
        raise requests.ConnectionError("offline")


def test_fetch_indicator_paginates_and_drops_nulls():
    s = FakeSession()
    recs = extract.fetch_indicator("SL.UEM.ADVN.ZS", session=s)
    assert [r["year"] for r in recs] == [2024, 2022]
    assert len(s.calls) == 2


def test_live_extract_covers_all_indicators():
    df, src = extract.extract_world_bank(session=FakeSession())
    assert src == "worldbank_api_live"
    assert set(df.indicator_id) == set(config.INDICATOR_IDS)


def test_falls_back_to_snapshot_when_api_down(monkeypatch):
    monkeypatch.setattr(extract.time, "sleep", lambda *_: None)
    df, src = extract.extract_world_bank(session=DownSession())
    assert src.startswith("worldbank_snapshot")
    assert len(df) > 100


def test_snapshot_has_known_values():
    df, _ = extract.extract_world_bank(offline=True)
    v = df.set_index(["indicator_id", "year"])["value"]
    assert v[("SL.UEM.ADVN.ZS", 2024)] == pytest.approx(12.771)
    assert v[("NY.GDP.MKTP.KD.ZG", 2020)] == pytest.approx(-6.1689, abs=1e-3)


def test_qlfs_seed_loads():
    df, _ = extract.extract_qlfs()
    assert isinstance(df, pd.DataFrame) and "graduate_unemployment_rate" in df
