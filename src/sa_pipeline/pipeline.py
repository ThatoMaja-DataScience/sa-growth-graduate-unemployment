"""Orchestrator: extract -> validate -> load (bronze) -> dbt build (silver/gold + tests) -> analyse.

Usage:
    python -m sa_pipeline.pipeline            # live World Bank API, snapshot fallback
    python -m sa_pipeline.pipeline --offline  # reproducible run from committed snapshot
"""
from __future__ import annotations

import argparse
import logging
import os
import subprocess
import sys
from datetime import datetime, timezone

from . import analysis, config, extract, load, quality

log = logging.getLogger("sa_pipeline")


def run_dbt() -> None:
    env = {**os.environ, "WAREHOUSE_PATH": str(config.WAREHOUSE_PATH)}
    cmd = ["dbt", "build", "--project-dir", str(config.DBT_DIR), "--profiles-dir", str(config.DBT_DIR)]
    log.info("Running: %s", " ".join(cmd))
    res = subprocess.run(cmd, env=env, capture_output=True, text=True)
    sys.stdout.write(res.stdout[-4000:])
    if res.returncode != 0:
        sys.stderr.write(res.stderr[-4000:])
        raise RuntimeError("dbt build failed — see output above")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--offline", action="store_true", help="use committed World Bank snapshot")
    ap.add_argument("--skip-analysis", action="store_true")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    started = datetime.now(timezone.utc).replace(tzinfo=None)
    run_id = load.new_run_id()
    con = load.connect()
    wb_src, wb_rows, q_rows = "", 0, 0
    try:
        # 1. Extract
        wb, wb_src = extract.extract_world_bank(offline=args.offline)
        qlfs, q_src = extract.extract_qlfs()
        log.info("Extracted %s World Bank rows (%s), %s QLFS rows", len(wb), wb_src, len(qlfs))

        # 2. Validate before loading
        for name, rep in (("worldbank", quality.check_world_bank(wb)), ("qlfs", quality.check_qlfs(qlfs))):
            for w in rep.warnings:
                log.warning("[%s] %s", name, w)
            if not rep.ok:
                raise ValueError(f"[{name}] data quality failed: {rep.failures}")

        # 3. Load bronze
        wb_rows = load.load_frame(con, wb, "worldbank_indicators", wb_src, run_id)
        q_rows = load.load_frame(con, qlfs, "qlfs_quarterly", q_src, run_id)
        con.close()  # release the file lock for dbt

        # 4. Transform + test (silver/gold)
        run_dbt()

        # 5. Analyse
        con = load.connect()
        if not args.skip_analysis:
            f = analysis.run(con)
            log.info("Graduate unemployment %s: %s%% -> %s%%", f["graduate_series_span"],
                     f["graduate_unemployment_first"], f["graduate_unemployment_last"])
        load.log_run(con, run_id, started, "success", wb_src, wb_rows, q_rows)
        log.info("Run %s finished OK", run_id)
        return 0
    except Exception as exc:  # noqa: BLE001 — record any failure in the run log
        log.exception("Pipeline failed")
        try:
            con = load.connect()
        except Exception:  # noqa: BLE001
            pass
        load.log_run(con, run_id, started, "failed", wb_src, wb_rows, q_rows, str(exc)[:500])
        return 1
    finally:
        try:
            con.close()
        except Exception:  # noqa: BLE001
            pass


if __name__ == "__main__":
    raise SystemExit(main())
