-- Singular test: in SA, graduates have always had lower unemployment than the national average.
-- Rows returned = failures.
select year, graduate_unemployment_pct, total_unemployment_pct
from {{ ref('fct_annual_growth_vs_graduate_unemployment') }}
where graduate_unemployment_pct >= total_unemployment_pct
