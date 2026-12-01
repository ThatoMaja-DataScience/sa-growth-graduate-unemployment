import pandas as pd

from sa_pipeline import config, extract, quality


def good_wb():
    return extract.extract_world_bank(offline=True)[0]


def test_snapshot_passes():
    assert quality.check_world_bank(good_wb()).ok


def test_detects_duplicates():
    df = good_wb()
    rep = quality.check_world_bank(pd.concat([df, df.head(1)]))
    assert any("duplicate" in f for f in rep.failures)


def test_detects_out_of_range_rate():
    df = good_wb()
    df.loc[df.indicator_id == "SL.UEM.ADVN.ZS", "value"] = 140.0
    assert not quality.check_world_bank(df).ok


def test_detects_missing_indicator():
    df = good_wb()
    rep = quality.check_world_bank(df[df.indicator_id != config.INDICATOR_IDS[0]])
    assert any("no data" in f for f in rep.failures)


def test_qlfs_seed_passes_with_gap_warning():
    rep = quality.check_qlfs(extract.extract_qlfs()[0])
    assert rep.ok
    assert any("without a graduate rate" in w for w in rep.warnings)


def test_qlfs_bad_period():
    df = extract.extract_qlfs()[0]
    df.loc[0, "period"] = "2024-Q1"
    assert not quality.check_qlfs(df).ok
