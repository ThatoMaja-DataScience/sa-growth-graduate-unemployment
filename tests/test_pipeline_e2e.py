"""End-to-end: run the whole pipeline offline into a temp warehouse and check the gold layer."""
import shutil

import duckdb
import pytest

from sa_pipeline import config, pipeline


@pytest.mark.skipif(shutil.which("dbt") is None, reason="dbt not installed")
def test_full_pipeline_offline(tmp_path, monkeypatch):
    wh = tmp_path / "wh.duckdb"
    monkeypatch.setattr(config, "WAREHOUSE_PATH", wh)
    monkeypatch.setattr(config, "REPORTS_DIR", tmp_path / "reports")
    monkeypatch.setattr(config, "FIGURES_DIR", tmp_path / "reports" / "figures")
    from sa_pipeline import load
    monkeypatch.setattr(load.connect, "__defaults__", (wh,))

    assert pipeline.main(["--offline"]) == 0

    con = duckdb.connect(str(wh), read_only=True)
    row = con.execute(
        "select graduate_unemployment_pct, gdp_growth_pct from gold.fct_annual_growth_vs_graduate_unemployment "
        "where year = 2024"
    ).fetchone()
    assert row == pytest.approx((12.771, 0.535), abs=1e-3)
    status = con.execute("select status from meta.pipeline_runs").fetchall()
    assert status == [("success",)]
    assert (tmp_path / "reports" / "FINDINGS.md").exists()
    assert len(list((tmp_path / "reports" / "figures").glob("*.png"))) == 4
