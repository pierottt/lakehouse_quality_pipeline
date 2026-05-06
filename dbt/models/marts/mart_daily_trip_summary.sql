select
    pickup_date,
    count(*) as total_trips,
    count(distinct trip_id) as distinct_trips,
    sum(passenger_count) as total_passengers,
    sum(trip_distance) as total_trip_distance,
    avg(trip_distance) as avg_trip_distance,
    sum(fare_amount) as total_fare_amount,
    avg(fare_amount) as avg_fare_amount,
    sum(tip_amount) as total_tip_amount,
    sum(total_amount) as total_amount,
    min(pickup_datetime) as first_pickup_at,
    max(pickup_datetime) as last_pickup_at,
    max(loaded_at) as last_loaded_at
from {{ ref('stg_nyc_taxi_trips') }}
group by pickup_date
