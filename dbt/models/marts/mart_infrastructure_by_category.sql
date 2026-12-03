select
    category,
    count(*) as object_count,
    count(*) filter (where object_name <> 'Без названия') as named_object_count,
    round(avg(latitude)::numeric, 6) as avg_latitude,
    round(avg(longitude)::numeric, 6) as avg_longitude
from {{ ref('stg_city_objects') }}
group by category
