-- Gold: one row per year joining real GDP growth with unemployment by education level.
with pivoted as (
    select
        year,
        max(case when metric = 'gdp_growth'             then value end) as gdp_growth_pct,
        max(case when metric = 'unemp_advanced_edu'     then value end) as graduate_unemployment_pct,
        max(case when metric = 'unemp_intermediate_edu' then value end) as intermediate_edu_unemployment_pct,
        max(case when metric = 'unemp_basic_edu'        then value end) as basic_edu_unemployment_pct,
        max(case when metric = 'unemp_total'            then value end) as total_unemployment_pct,
        max(case when metric = 'unemp_youth_15_24'      then value end) as youth_unemployment_pct
    from {{ ref('stg_worldbank_indicators') }}
    group by year
)
select
    year,
    case
        when year between 1994 and 1999 then '1 Post-1994 transition'
        when year between 2000 and 2007 then '2 Commodity boom'
        when year between 2008 and 2019 then '3 GFC & stagnation'
        when year between 2020 and 2021 then '4 COVID shock'
        when year >= 2022              then '5 Post-COVID'
    end as era,
    gdp_growth_pct,
    graduate_unemployment_pct,
    intermediate_edu_unemployment_pct,
    basic_edu_unemployment_pct,
    total_unemployment_pct,
    youth_unemployment_pct,
    -- year-on-year change in graduate unemployment (percentage points); null across data gaps
    case when lag(year) over (order by year) = year - 1
         then round(graduate_unemployment_pct - lag(graduate_unemployment_pct) over (order by year), 3)
    end as graduate_unemployment_change_pp,
    -- how much a degree "protects" vs basic education
    round(basic_edu_unemployment_pct - graduate_unemployment_pct, 3) as degree_protection_gap_pp,
    round(graduate_unemployment_pct / nullif(total_unemployment_pct, 0), 3) as graduate_to_total_ratio,
    -- previous year's growth, for lagged-response analysis
    case when lag(year) over (order by year) = year - 1
         then lag(gdp_growth_pct) over (order by year)
    end as gdp_growth_prev_year_pct
from pivoted
where year >= 1991
order by year
