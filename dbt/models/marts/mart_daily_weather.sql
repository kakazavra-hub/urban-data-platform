select
    city,
    cast(observed_at at time zone 'Asia/Yekaterinburg' as date) as observation_date,
    round(avg(temperature_c)::numeric, 2) as avg_temperature_c,
    round(min(temperature_c)::numeric, 2) as min_temperature_c,
    round(max(temperature_c)::numeric, 2) as max_temperature_c,
    round(sum(coalesce(precipitation_mm, 0))::numeric, 2) as precipitation_total_mm,
    round(avg(wind_speed_kmh)::numeric, 2) as avg_wind_speed_kmh,
    count(*) as observation_count
from {{ ref('stg_weather') }}
group by city, cast(observed_at at time zone 'Asia/Yekaterinburg' as date)
