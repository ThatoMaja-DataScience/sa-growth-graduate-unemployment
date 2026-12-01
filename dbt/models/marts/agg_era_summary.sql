-- Gold: averages per economic era — the headline comparison table.
select
    era,
    min(year) as from_year,
    max(year) as to_year,
    round(avg(gdp_growth_pct), 2)              as avg_gdp_growth_pct,
    round(avg(graduate_unemployment_pct), 2)   as avg_graduate_unemployment_pct,
    round(avg(total_unemployment_pct), 2)      as avg_total_unemployment_pct,
    round(avg(degree_protection_gap_pp), 2)    as avg_degree_protection_gap_pp,
    count(graduate_unemployment_pct)           as years_with_graduate_data
from {{ ref('fct_annual_growth_vs_graduate_unemployment') }}
where era is not null
group by era
order by era
