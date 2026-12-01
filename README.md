# 🇿🇦 Economic Growth vs Graduate Unemployment in South Africa

An end-to-end **ELT data engineering pipeline** that ingests official macro and labour-market statistics,
validates them, models them in a **DuckDB** warehouse with **dbt** (bronze → silver → gold), tests every
layer, and publishes an analysis of one question:

> **Does economic growth explain why South African graduates are struggling to find work?**

![Growth vs graduate unemployment](reports/figures/01_growth_vs_graduate_unemployment.png)

---

## Key findings

| | |
|---|---|
| Unemployment among people with tertiary education | **3.4% (2007) → 12.8% (2024)**, peak **14.8% in 2021** |
| Average real GDP growth, 2000–2007 vs 2008–2019 | **4.29%** vs **1.59%** a year |
| Latest Stats SA QLFS (Q2 2026) | graduates **12.4%** vs national **33.6%** |
| Same-year growth → change in graduate unemployment | r = −0.11, p = 0.62 (no effect) |
| Previous-year growth, excluding COVID years | r = −0.05, p = 0.84 (no effect) |

**Takeaways**

1. **The long-run rise tracks the growth regime, not the growth cycle.** Graduate unemployment averaged 4.9% in
   the 2000–07 commodity boom, 8.2% in the 2008–19 stagnation, and ~13.4% since 2022.
2. **Year-to-year growth barely moves it.** An Okun's-law-style regression finds no significant link in normal
   years. The only "significant" result (lagged growth, p = 0.036) disappears once the 2020 contraction / 2021
   jump is excluded — a good example of why robustness checks belong in the pipeline.
3. **A degree still protects.** Graduates face roughly a third of the unemployment rate of people with basic
   education — but unemployment rose at *every* education level.

Full auto-generated write-up: [`reports/FINDINGS.md`](reports/FINDINGS.md)

| | |
|---|---|
| ![](reports/figures/02_unemployment_by_education.png) | ![](reports/figures/04_quarterly_qlfs.png) |

![Okun test](reports/figures/03_okun_scatter.png)

---

## Architecture

```mermaid
flowchart LR
    subgraph Sources
        WB[World Bank WDI API<br/>6 indicators, paginated]
        QL[Stats SA QLFS<br/>quarterly releases]
    end
    subgraph Extract
        EX[extract.py<br/>retries + backoff<br/>snapshot fallback]
        RAW[(data/raw<br/>landing JSON)]
    end
    DQ{quality.py<br/>pre-load gate}
    subgraph DuckDB warehouse
        B[(bronze<br/>raw + lineage cols)]
        S[(silver<br/>dbt staging views)]
        G[(gold<br/>dbt marts + tests)]
        M[(meta.pipeline_runs)]
    end
    AN[analysis.py<br/>regressions, charts,<br/>FINDINGS.md]

    WB --> EX --> RAW
    QL --> EX
    EX --> DQ -->|pass| B --> S --> G --> AN
    DQ -->|fail| M
    AN --> M
```

| Layer | What happens | Tech |
|---|---|---|
| **Extract** | Paginated World Bank API client with retries/exponential backoff; raw responses landed as timestamped JSON. Falls back to a committed snapshot so runs are reproducible offline/CI. | `requests` |
| **Validate** | Fail-fast gate before loading: schema, duplicates, nulls, plausible ranges, freshness warnings. | `pandas` |
| **Load (bronze)** | Full-refresh load (publishers revise history) with `_source`, `_run_id`, `_loaded_at` lineage columns. | DuckDB |
| **Transform (silver/gold)** | Typing, dedup (latest load wins), pivot to one row per year, derived metrics (YoY change, degree-protection gap, lagged growth, eras). | dbt-duckdb |
| **Test** | 16 dbt data tests (unique, not_null, accepted_values, custom business rules) + 12 pytest tests incl. a full end-to-end run. | dbt, pytest |
| **Serve** | Regression analysis with robustness checks, 4 charts, markdown + JSON + CSV outputs. | scipy, matplotlib |
| **Observe** | Every run is logged to `meta.pipeline_runs` (status, source used, row counts, error). | DuckDB |
| **Automate** | GitHub Actions: tests on every push, monthly scheduled refresh from the live API, reports uploaded as artifacts. | GitHub Actions, Docker |

### Gold models

| Model | Grain | Purpose |
|---|---|---|
| `fct_annual_growth_vs_graduate_unemployment` | year | GDP growth + unemployment by education level, YoY change, protection gap, lagged growth, era |
| `fct_quarterly_labour_market` | quarter | QLFS official vs graduate rate, graduate advantage, YoY change |
| `agg_era_summary` | era | Headline comparison across economic eras |

---

## Data sources

| Source | Indicator | Notes |
|---|---|---|
| World Bank WDI | `NY.GDP.MKTP.KD.ZG` real GDP growth | 1961–2025 |
| World Bank WDI | `SL.UEM.ADVN.ZS` unemployment, advanced (tertiary) education | 2000–2024, ILO-based; 2012 missing |
| World Bank WDI | `SL.UEM.INTM.ZS`, `SL.UEM.BASC.ZS` unemployment, intermediate / basic education | 2000–2024 |
| World Bank WDI | `SL.UEM.TOTL.ZS`, `SL.UEM.1524.ZS` total & youth unemployment (ILO modelled) | 1991–2025 |
| Stats SA QLFS | Official & graduate (degree) unemployment rates, quarterly | 2022Q3–2026Q3, transcribed from release presentations/statements; source recorded per row in [`data/seed/qlfs_quarterly_rates.csv`](data/seed/qlfs_quarterly_rates.csv) |

World Bank snapshot taken 2026-12-01. Stats SA publishes QLFS in PDF/Excel without a stable API, so those figures
are a curated seed; three quarters without a confirmed graduate figure are kept as `NULL` rather than guessed.

**Definitions differ:** the World Bank "advanced education" series counts all post-school qualifications
(diplomas, certificates, degrees), so it sits above Stats SA's degree-only "graduate" rate.

---

## Run it

```bash
git clone https://github.com/ThatoMaja-DataScience/sa-growth-graduate-unemployment.git
cd sa-growth-graduate-unemployment
python -m venv .venv && source .venv/bin/activate
make install

make run            # live World Bank API (snapshot fallback)
make run-offline    # fully reproducible from committed snapshot
make test           # pytest: unit + end-to-end
make dbt-docs       # lineage graph at http://localhost:8080
```

Docker:

```bash
docker build -t sa-labour .
docker run --rm -v "$PWD/reports:/app/reports" sa-labour
```

Query the warehouse yourself:

```bash
duckdb data/warehouse.duckdb "select * from gold.agg_era_summary"
```

## Project structure

```
├── src/sa_pipeline/
│   ├── config.py        # indicators, paths, bounds
│   ├── extract.py       # World Bank API client + QLFS seed
│   ├── quality.py       # pre-load data-quality gate
│   ├── load.py          # bronze loader + run log
│   ├── analysis.py      # stats, charts, report
│   └── pipeline.py      # orchestrator CLI
├── dbt/models/
│   ├── staging/         # silver views
│   └── marts/           # gold tables
├── dbt/tests/           # custom business-rule tests
├── data/seed/           # snapshot + QLFS seed
├── reports/             # generated findings + figures
├── tests/               # pytest
├── Dockerfile, Makefile
└── .github/workflows/pipeline.yml
```

## Possible extensions

- Add provincial QLFS data and sector employment (QES) to test the skills-mismatch hypothesis.
- Swap the orchestrator for Airflow/Dagster and DuckDB for Postgres/BigQuery/Snowflake.
- Incremental loads with SCD-2 snapshots to track publisher revisions over time.
- Streamlit dashboard on top of the gold layer.

---

*Built by Thato Maja. Data © World Bank (CC BY 4.0) and Statistics South Africa.*
