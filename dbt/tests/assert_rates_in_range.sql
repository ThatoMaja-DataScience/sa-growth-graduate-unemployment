select * from {{ ref('fct_annual_growth_vs_graduate_unemployment') }}
where graduate_unemployment_pct not between 0 and 100
   or total_unemployment_pct   not between 0 and 100
   or gdp_growth_pct           not between -20 and 20
