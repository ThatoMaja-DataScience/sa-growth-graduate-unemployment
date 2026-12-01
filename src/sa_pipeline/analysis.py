"""Analysis layer: reads gold tables, computes statistics, renders figures and a findings report."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from scipy import stats  # noqa: E402

from . import config  # noqa: E402

# Validated categorical palette (fixed order) + recessive inks.
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK_2, GRID, NEUTRAL = "#191919", "#666666", "#e6e6e6", "#9a9a9a"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.edgecolor": GRID,
        "axes.labelcolor": INK_2,
        "axes.titlecolor": INK,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": INK_2,
        "ytick.color": INK_2,
        "legend.frameon": False,
        "figure.dpi": 150,
    }
)


COVID_YEARS = (2020, 2021)


@dataclass
class Regression:
    x: str
    y: str
    n: int
    slope: float
    intercept: float
    r: float
    r_squared: float
    p_value: float


def fit(df: pd.DataFrame, x: str, y: str) -> Regression:
    d = df[[x, y]].dropna()
    res = stats.linregress(d[x], d[y])
    return Regression(x, y, len(d), res.slope, res.intercept, res.rvalue, res.rvalue**2, res.pvalue)


def load_gold(con) -> dict[str, pd.DataFrame]:
    return {
        "annual": con.execute("select * from gold.fct_annual_growth_vs_graduate_unemployment order by year").df(),
        "quarterly": con.execute("select * from gold.fct_quarterly_labour_market order by quarter_start").df(),
        "eras": con.execute("select * from gold.agg_era_summary order by era").df(),
    }


def compute_findings(annual: pd.DataFrame) -> dict:
    g = annual.dropna(subset=["graduate_unemployment_pct"])
    first, last = g.iloc[0], g.iloc[-1]
    low = g.loc[g["graduate_unemployment_pct"].idxmin()]
    high = g.loc[g["graduate_unemployment_pct"].idxmax()]
    window = annual[annual["year"].between(int(first.year), int(last.year))]

    okun = fit(annual, "gdp_growth_pct", "graduate_unemployment_change_pp")
    okun_lag = fit(annual, "gdp_growth_prev_year_pct", "graduate_unemployment_change_pp")
    ex_covid = annual[~annual["year"].isin(COVID_YEARS)]
    okun_ex = fit(ex_covid, "gdp_growth_pct", "graduate_unemployment_change_pp")
    okun_lag_ex = fit(ex_covid, "gdp_growth_prev_year_pct", "graduate_unemployment_change_pp")
    levels = fit(annual, "gdp_growth_pct", "graduate_unemployment_pct")
    trend = fit(g.assign(t=g["year"]), "t", "graduate_unemployment_pct")

    return {
        "graduate_series_span": f"{int(first.year)}-{int(last.year)}",
        "graduate_unemployment_first": round(float(first.graduate_unemployment_pct), 1),
        "graduate_unemployment_last": round(float(last.graduate_unemployment_pct), 1),
        "graduate_unemployment_min": {"year": int(low.year), "value": round(float(low.graduate_unemployment_pct), 1)},
        "graduate_unemployment_max": {"year": int(high.year), "value": round(float(high.graduate_unemployment_pct), 1)},
        "avg_gdp_growth_same_window": round(float(window["gdp_growth_pct"].mean()), 2),
        "graduate_trend_pp_per_year": round(trend.slope, 3),
        "okun_same_year": asdict(okun),
        "okun_lagged_one_year": asdict(okun_lag),
        "okun_same_year_ex_covid": asdict(okun_ex),
        "okun_lagged_ex_covid": asdict(okun_lag_ex),
        "levels_correlation": asdict(levels),
        "degree_protection_gap_first": round(float(first.degree_protection_gap_pp), 1),
        "degree_protection_gap_last": round(float(last.degree_protection_gap_pp), 1),
    }


# ---------------------------------------------------------------- figures
def _save(fig, name: str):
    config.FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    path = config.FIGURES_DIR / name
    fig.savefig(path, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return path


def fig_growth_vs_graduates(annual: pd.DataFrame):
    """Two aligned panels (no dual axis): GDP growth bars on top, graduate unemployment below."""
    d = annual[annual["year"] >= 2000]
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10, 6.4), sharex=True, gridspec_kw={"height_ratios": [1, 1.3]})
    colors = [NEUTRAL if v >= 0 else ORANGE for v in d["gdp_growth_pct"]]
    ax1.bar(d["year"], d["gdp_growth_pct"], color=colors, width=0.72)
    ax1.axhline(0, color=INK_2, lw=0.8)
    ax1.set_title("Real GDP growth (%)")
    ax1.annotate("COVID-19", (2020, d.set_index("year").loc[2020, "gdp_growth_pct"]),
                 xytext=(2016.2, -5.2), color=INK_2, fontsize=9,
                 arrowprops={"arrowstyle": "-", "color": INK_2, "lw": 0.8})
    ax1.annotate("Global financial crisis", (2009, d.set_index("year").loc[2009, "gdp_growth_pct"]),
                 xytext=(2010.2, -3.6), color=INK_2, fontsize=9,
                 arrowprops={"arrowstyle": "-", "color": INK_2, "lw": 0.8})

    g = d.dropna(subset=["graduate_unemployment_pct"])
    ax2.plot(g["year"], g["graduate_unemployment_pct"], color=BLUE, lw=2, marker="o", ms=4.5)
    ax2.set_title("Unemployment rate of people with tertiary education (%)")
    ax2.set_ylim(0, max(16, g["graduate_unemployment_pct"].max() + 2))
    for yr in (int(g.year.iloc[0]), 2007, 2021, int(g.year.iloc[-1])):
        if yr in set(g.year):
            v = g.set_index("year").loc[yr, "graduate_unemployment_pct"]
            ax2.annotate(f"{v:.1f}%", (yr, v), xytext=(0, 8), textcoords="offset points",
                         ha="center", color=INK, fontsize=9)
    ax2.set_xlabel("Year")
    lo = g.loc[g["graduate_unemployment_pct"].idxmin()]
    last = g.iloc[-1]
    fig.suptitle(f"South Africa: as growth slowed, graduate unemployment rose from "
                 f"{lo.graduate_unemployment_pct:.1f}% ({int(lo.year)}) to {last.graduate_unemployment_pct:.1f}% ({int(last.year)})",
                 x=0.012, ha="left", fontsize=13, fontweight="bold", color=INK)
    fig.text(0.012, -0.01, "Source: World Bank WDI (NY.GDP.MKTP.KD.ZG, SL.UEM.ADVN.ZS; ILO estimates). "
             "2012 has no tertiary-education observation.", color=INK_2, fontsize=8)
    fig.tight_layout()
    return _save(fig, "01_growth_vs_graduate_unemployment.png")


def fig_by_education(annual: pd.DataFrame):
    d = annual.dropna(subset=["graduate_unemployment_pct"])
    fig, ax = plt.subplots(figsize=(10, 5))
    series = [
        ("basic_edu_unemployment_pct", "Basic education", ORANGE),
        ("intermediate_edu_unemployment_pct", "Intermediate education", AQUA),
        ("graduate_unemployment_pct", "Tertiary (graduates)", BLUE),
    ]
    for col, label, c in series:
        ax.plot(d["year"], d[col], color=c, lw=2, label=label)
        ax.annotate(label, (d["year"].iloc[-1], d[col].iloc[-1]), xytext=(6, 0),
                    textcoords="offset points", va="center", color=INK, fontsize=9)
    ax.set_ylim(0, 45)
    ax.set_xlim(d["year"].min() - 0.5, d["year"].max() + 4.5)
    ax.set_ylabel("Unemployment rate (%)")
    ax.set_title("Unemployment rose at every education level — graduates included", fontsize=13)
    ax.legend(loc="upper left", ncol=3)
    fig.text(0.012, -0.02, "Source: World Bank WDI (SL.UEM.BASC.ZS, SL.UEM.INTM.ZS, SL.UEM.ADVN.ZS).",
             color=INK_2, fontsize=8)
    fig.tight_layout()
    return _save(fig, "02_unemployment_by_education.png")


def fig_okun(annual: pd.DataFrame, same: dict, lagged: dict):
    """Side-by-side scatter: same-year vs previous-year growth against the change in graduate unemployment."""
    fig, axes = plt.subplots(1, 2, figsize=(11, 5), sharey=True)
    panels = [("gdp_growth_pct", "GDP growth, same year (%)", same, "Same year"),
              ("gdp_growth_prev_year_pct", "GDP growth, previous year (%)", lagged, "One-year lag")]
    for ax, (xcol, xlabel, reg, title) in zip(axes, panels):
        d = annual.dropna(subset=[xcol, "graduate_unemployment_change_pp"])
        ax.axhline(0, color=INK_2, lw=0.8)
        ax.axvline(0, color=INK_2, lw=0.8)
        ax.scatter(d[xcol], d["graduate_unemployment_change_pp"], s=46, color=BLUE,
                   edgecolor="white", linewidth=1.5, zorder=3)
        xs = np.linspace(d[xcol].min(), d[xcol].max(), 50)
        ax.plot(xs, reg["intercept"] + reg["slope"] * xs, color=INK_2, lw=1.5, ls="--")
        for _, r in d.iterrows():
            if r.year in (2009, 2010, 2020, 2021, 2022):
                ax.annotate(int(r.year), (r[xcol], r.graduate_unemployment_change_pp),
                            xytext=(6, 4), textcoords="offset points", fontsize=9, color=INK)
        ax.set_xlabel(xlabel)
        ax.set_title(title)
        ax.text(0.02, 0.97, f"slope {reg['slope']:+.2f} pp per 1% growth\n"
                f"r = {reg['r']:.2f}, R² = {reg['r_squared']:.2f}, p = {reg['p_value']:.3f}, n = {reg['n']}",
                transform=ax.transAxes, ha="left", va="top", fontsize=9, color=INK_2)
    axes[0].set_ylabel("Change in graduate unemployment (pp)")
    fig.suptitle("Okun-style test: the only growth signal comes from the COVID swing (2020 → 2021)",
                 x=0.012, ha="left", fontsize=13, fontweight="bold", color=INK)
    fig.tight_layout()
    return _save(fig, "03_okun_scatter.png")


def fig_quarterly(q: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(10, 4.8))
    x = np.arange(len(q))
    ax.plot(x, q["official_unemployment_rate"], color=ORANGE, lw=2, marker="o", ms=4, label="Official (all)")
    g = q["graduate_unemployment_rate"]
    ax.plot(x, g, color=BLUE, lw=2, marker="o", ms=4, label="Graduates (degree)")
    for i, (_, r) in enumerate(q.iterrows()):
        if i in (0, len(q) - 1) and pd.notna(r.official_unemployment_rate):
            ax.annotate(f"{r.official_unemployment_rate:.1f}%", (i, r.official_unemployment_rate),
                        xytext=(0, 8), textcoords="offset points", ha="center", fontsize=9, color=INK)
    last_g = g.last_valid_index()
    ax.annotate(f"{g[last_g]:.1f}%", (last_g, g[last_g]), xytext=(0, 8), textcoords="offset points",
                ha="center", fontsize=9, color=INK)
    ax.set_xticks(x, q["period"], rotation=45, ha="right")
    ax.set_ylim(0, 40)
    ax.set_ylabel("Unemployment rate (%)")
    ax.set_title("Stats SA QLFS: quarterly official vs graduate unemployment", fontsize=12)
    ax.legend(loc="center right")
    fig.text(0.012, -0.04, "Source: Stats SA Quarterly Labour Force Survey releases. Gaps = quarters not captured in seed.",
             color=INK_2, fontsize=8)
    fig.tight_layout()
    return _save(fig, "04_quarterly_qlfs.png")


# ---------------------------------------------------------------- report
def _interpret(same: dict, lag: dict, lag_ex: dict) -> str:
    def sig(r):
        return "significant" if r["p_value"] < 0.05 else "not significant"
    return (
        f"Same-year growth has no detectable effect (r = {same['r']:.2f}, p = {same['p_value']:.2f}). "
        f"Lagged growth looks {sig(lag)} on the full sample (r = {lag['r']:.2f}, p = {lag['p_value']:.3f}), "
        f"but that result is driven by the COVID swing — the 2020 contraction followed by the 2021 jump. "
        f"Excluding 2020-21 the lagged link is {sig(lag_ex)} (r = {lag_ex['r']:.2f}, p = {lag_ex['p_value']:.2f}). "
        "**Conclusion:** in normal years GDP growth explains almost none of the year-to-year change in graduate "
        "unemployment. The long-run rise lines up with the shift from the 4%+ growth era to the ~1.5% era (see the "
        "era table), which points to slow-moving, structural drivers (graduate supply, skills mismatch, weak "
        "formal-sector hiring) rather than short-run growth cycles. This project does not test those drivers directly."
    )


def write_report(f: dict, eras: pd.DataFrame, q: pd.DataFrame) -> None:
    ok, lag = f["okun_same_year"], f["okun_lagged_one_year"]
    ex, lex = f["okun_same_year_ex_covid"], f["okun_lagged_ex_covid"]
    q_last = q.dropna(subset=["graduate_unemployment_rate"]).iloc[-1]
    md = f"""# Findings: economic growth vs graduate unemployment in South Africa

_Generated automatically by the pipeline from the `gold` schema. Do not edit by hand._

## Headline numbers
- Unemployment among people with tertiary education rose from **{f['graduate_unemployment_first']}%** to
  **{f['graduate_unemployment_last']}%** over {f['graduate_series_span']}
  (low {f['graduate_unemployment_min']['value']}% in {f['graduate_unemployment_min']['year']},
  peak {f['graduate_unemployment_max']['value']}% in {f['graduate_unemployment_max']['year']}).
- Linear trend: **+{f['graduate_trend_pp_per_year']} percentage points per year**.
- Average real GDP growth over the same window: **{f['avg_gdp_growth_same_window']}%** a year.
- The "degree protection gap" (basic-education minus tertiary unemployment) went from
  {f['degree_protection_gap_first']} pp to {f['degree_protection_gap_last']} pp.
- Latest QLFS quarter with a graduate figure ({q_last.period}): graduates **{q_last.graduate_unemployment_rate}%**
  vs national **{q_last.official_unemployment_rate}%**.

## Does growth explain graduate unemployment?
| Model | n | slope | r | R² | p |
|---|---|---|---|---|---|
| Δ graduate unemployment ~ GDP growth (same year) | {ok['n']} | {ok['slope']:.3f} | {ok['r']:.2f} | {ok['r_squared']:.2f} | {ok['p_value']:.3f} |
| Δ graduate unemployment ~ GDP growth (previous year) | {lag['n']} | {lag['slope']:.3f} | {lag['r']:.2f} | {lag['r_squared']:.2f} | {lag['p_value']:.3f} |
| Same year, excluding 2020-21 | {ex['n']} | {ex['slope']:.3f} | {ex['r']:.2f} | {ex['r_squared']:.2f} | {ex['p_value']:.3f} |
| Previous year, excluding 2020-21 | {lex['n']} | {lex['slope']:.3f} | {lex['r']:.2f} | {lex['r_squared']:.2f} | {lex['p_value']:.3f} |

{_interpret(ok, lag, f['okun_lagged_ex_covid'])}

A negative slope is the Okun's-law expectation (faster growth → falling unemployment).
Read the R² as "share of year-to-year movement in graduate unemployment explained by growth".

## By economic era
{eras.astype(object).where(eras.notna(), None).to_markdown(index=False, floatfmt='.2f', missingval='–')}

## Caveats
- World Bank tertiary-education unemployment (ILO-modelled, *advanced education*) includes diplomas and
  certificates, so it runs higher than Stats SA's degree-only "graduate" rate.
- Annual series are short (≈24 points) and include the COVID-19 outlier; correlations are descriptive, not causal.
- Stats SA moved to newer ICLS reporting standards in 2025; small breaks between releases are possible.
"""
    config.REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    (config.REPORTS_DIR / "FINDINGS.md").write_text(md)
    (config.REPORTS_DIR / "findings.json").write_text(json.dumps(f, indent=2, default=float))


def run(con) -> dict:
    gold = load_gold(con)
    findings = compute_findings(gold["annual"])
    fig_growth_vs_graduates(gold["annual"])
    fig_by_education(gold["annual"])
    fig_okun(gold["annual"], findings["okun_same_year"], findings["okun_lagged_one_year"])
    fig_quarterly(gold["quarterly"])
    write_report(findings, gold["eras"], gold["quarterly"])
    gold["annual"].to_csv(config.REPORTS_DIR / "annual_growth_vs_graduate_unemployment.csv", index=False)
    return findings
