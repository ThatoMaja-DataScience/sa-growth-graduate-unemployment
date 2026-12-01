-- Gold: QLFS quarterly view with the gap between graduates and the national rate.
select
    period,
    year,
    quarter,
    quarter_start,
    official_unemployment_rate,
    graduate_unemployment_rate,
    round(official_unemployment_rate - graduate_unemployment_rate, 1) as graduate_advantage_pp,
    round(graduate_unemployment_rate
          - lag(graduate_unemployment_rate, 4) over (order by quarter_start), 1) as graduate_rate_yoy_pp,
    graduate_source
from {{ ref('stg_qlfs_quarterly') }}
order by quarter_start
