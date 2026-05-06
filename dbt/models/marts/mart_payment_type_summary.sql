select
    payment_type,
    payment_type_name,
    count(*) as total_trips,
    sum(fare_amount) as total_fare_amount,
    avg(fare_amount) as avg_fare_amount,
    sum(total_amount) as total_amount,
    avg(total_amount) as avg_total_amount,
    sum(tip_amount) as total_tip_amount,
    avg(trip_distance) as avg_trip_distance,
    min(pickup_date) as first_pickup_date,
    max(pickup_date) as last_pickup_date
from {{ ref('stg_nyc_taxi_trips') }}
group by payment_type, payment_type_name
