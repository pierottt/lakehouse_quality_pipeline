select
    cast(location_id as integer) as location_id,
    nullif(trim(cast(borough as text)), '') as borough,
    nullif(trim(cast(zone as text)), '') as zone,
    nullif(trim(cast(service_zone as text)), '') as service_zone
from {{ source('raw_taxi', 'taxi_zone_lookup') }}
