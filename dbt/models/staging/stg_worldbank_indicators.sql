-- Silver: typed, renamed, deduplicated World Bank observations.
with src as (
    select
        cast(indicator_id as varchar) as indicator_id,
        cast(country_iso3 as varchar) as country_iso3,
        cast(year as integer)         as year,
        cast(value as double)         as value,
        _source,
        _loaded_at
    from {{ source('bronze', 'worldbank_indicators') }}
    where value is not null
),
dedup as (
    select *,
        row_number() over (partition by indicator_id, country_iso3, year order by _loaded_at desc) as rn
    from src
)
select
    indicator_id,
    case indicator_id
        when 'NY.GDP.MKTP.KD.ZG' then 'gdp_growth'
        when 'SL.UEM.ADVN.ZS'    then 'unemp_advanced_edu'
        when 'SL.UEM.INTM.ZS'    then 'unemp_intermediate_edu'
        when 'SL.UEM.BASC.ZS'    then 'unemp_basic_edu'
        when 'SL.UEM.TOTL.ZS'    then 'unemp_total'
        when 'SL.UEM.1524.ZS'    then 'unemp_youth_15_24'
    end as metric,
    country_iso3,
    year,
    round(value, 3) as value,
    _source as source
from dedup
where rn = 1
