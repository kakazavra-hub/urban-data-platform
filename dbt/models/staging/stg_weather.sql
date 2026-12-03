select
    id as weather_id,
    city,
    observed_at,
    temperature_c,
    feels_like_c,
    precipitation_mm,
    wind_speed_kmh,
    relative_humidity_pct,
    weather_code,
    source
from {{ source('raw', 'weather_observations') }}
where observed_at is not null
