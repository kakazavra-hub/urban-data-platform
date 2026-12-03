select
    id as city_object_id,
    osm_type,
    osm_id,
    coalesce(nullif(trim(name), ''), 'Без названия') as object_name,
    category,
    latitude,
    longitude,
    source,
    updated_at
from {{ source('raw', 'city_objects') }}
where latitude between 54.8 and 55.5
  and longitude between 60.8 and 62.0
