# Findings: economic growth vs graduate unemployment in South Africa

_Generated automatically by the pipeline from the `gold` schema. Do not edit by hand._

## Headline numbers
- Unemployment among people with tertiary education rose from **5.9%** to
  **12.8%** over 2000-2024
  (low 3.4% in 2007,
  peak 14.8% in 2021).
- Linear trend: **+0.404 percentage points per year**.
- Average real GDP growth over the same window: **2.22%** a year.
- The "degree protection gap" (basic-education minus tertiary unemployment) went from
  27.3 pp to 26.5 pp.
- Latest QLFS quarter with a graduate figure (2026Q2): graduates **12.4%**
  vs national **33.6%**.

## Does growth explain graduate unemployment?
| Model | n | slope | r | R² | p |
|---|---|---|---|---|---|
| Δ graduate unemployment ~ GDP growth (same year) | 22 | -0.047 | -0.11 | 0.01 | 0.618 |
| Δ graduate unemployment ~ GDP growth (previous year) | 22 | -0.186 | -0.45 | 0.20 | 0.036 |
| Same year, excluding 2020-21 | 20 | -0.110 | -0.22 | 0.05 | 0.348 |
| Previous year, excluding 2020-21 | 20 | -0.024 | -0.05 | 0.00 | 0.840 |

Same-year growth has no detectable effect (r = -0.11, p = 0.62). Lagged growth looks significant on the full sample (r = -0.45, p = 0.036), but that result is driven by the COVID swing — the 2020 contraction followed by the 2021 jump. Excluding 2020-21 the lagged link is not significant (r = -0.05, p = 0.84). **Conclusion:** in normal years GDP growth explains almost none of the year-to-year change in graduate unemployment. The long-run rise lines up with the shift from the 4%+ growth era to the ~1.5% era (see the era table), which points to slow-moving, structural drivers (graduate supply, skills mismatch, weak formal-sector hiring) rather than short-run growth cycles. This project does not test those drivers directly.

A negative slope is the Okun's-law expectation (faster growth → falling unemployment).
Read the R² as "share of year-to-year movement in graduate unemployment explained by growth".

## By economic era
| era                    |   from_year |   to_year |   avg_gdp_growth_pct |   avg_graduate_unemployment_pct |   avg_total_unemployment_pct |   avg_degree_protection_gap_pp |   years_with_graduate_data |
|:-----------------------|------------:|----------:|---------------------:|--------------------------------:|-----------------------------:|-------------------------------:|---------------------------:|
| 1 Post-1994 transition |        1994 |      1999 |                 2.68 |                            –    |                        22.74 |                           –    |                          0 |
| 2 Commodity boom       |        2000 |      2007 |                 4.29 |                            4.88 |                        22.54 |                          29.40 |                          8 |
| 3 GFC & stagnation     |        2008 |      2019 |                 1.59 |                            8.20 |                        25.29 |                          23.55 |                         11 |
| 4 COVID shock          |        2020 |      2021 |                -0.65 |                           13.30 |                        31.61 |                          25.03 |                          2 |
| 5 Post-COVID           |        2022 |      2025 |                 1.13 |                           13.36 |                        32.51 |                          26.42 |                          3 |

## Caveats
- World Bank tertiary-education unemployment (ILO-modelled, *advanced education*) includes diplomas and
  certificates, so it runs higher than Stats SA's degree-only "graduate" rate.
- Annual series are short (≈24 points) and include the COVID-19 outlier; correlations are descriptive, not causal.
- Stats SA moved to newer ICLS reporting standards in 2025; small breaks between releases are possible.
