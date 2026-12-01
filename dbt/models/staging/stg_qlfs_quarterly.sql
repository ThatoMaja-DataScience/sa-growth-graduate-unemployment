-- Silver: QLFS quarterly rates with parsed calendar fields.
select
    period,
    cast(substr(period, 1, 4) as integer)               as year,
    cast(substr(period, 6, 1) as integer)               as quarter,
    make_date(cast(substr(period, 1, 4) as integer),
              (cast(substr(period, 6, 1) as integer) - 1) * 3 + 1, 1) as quarter_start,
    cast(official_unemployment_rate as double)          as official_unemployment_rate,
    cast(graduate_unemployment_rate as double)          as graduate_unemployment_rate,
    graduate_source
from {{ source('bronze', 'qlfs_quarterly') }}
