import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest


@pytest.fixture(autouse=True)
def _isolate_raw_zone(tmp_path, monkeypatch):
    from sa_pipeline import config
    monkeypatch.setattr(config, "RAW_DIR", tmp_path / "raw")
