"""Load layer: write extracted data into the DuckDB 'bronze' schema with lineage columns."""
from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path

import duckdb
import pandas as pd

from . import config

DDL = """
create schema if not exists bronze;
create schema if not exists meta;

create table if not exists meta.pipeline_runs (
    run_id       varchar primary key,
    started_at   timestamp,
    finished_at  timestamp,
    status       varchar,
    wb_source    varchar,
    wb_rows      integer,
    qlfs_rows    integer,
    message      varchar
);
"""


def connect(path: Path | str = config.WAREHOUSE_PATH) -> duckdb.DuckDBPyConnection:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(path))
    con.execute(DDL)
    return con


def new_run_id() -> str:
    return uuid.uuid4().hex[:12]


def load_frame(con, df: pd.DataFrame, table: str, source: str, run_id: str) -> int:
    """Full-refresh load (sources are small, revised retroactively by publishers)."""
    out = df.copy()
    out["_source"] = source
    out["_run_id"] = run_id
    out["_loaded_at"] = datetime.now(timezone.utc).replace(tzinfo=None)
    con.register("_incoming", out)
    con.execute(f"create or replace table bronze.{table} as select * from _incoming")
    con.unregister("_incoming")
    return len(out)


def log_run(con, run_id, started_at, status, wb_source="", wb_rows=0, qlfs_rows=0, message=""):
    con.execute(
        "insert or replace into meta.pipeline_runs values (?, ?, ?, ?, ?, ?, ?, ?)",
        [
            run_id,
            started_at,
            datetime.now(timezone.utc).replace(tzinfo=None),
            status,
            wb_source,
            wb_rows,
            qlfs_rows,
            message,
        ],
    )
