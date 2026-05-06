select *
from {{ ref('stg_nyc_taxi_trips') }}
where trip_distance < 0
   or fare_amount < -100
   or fare_amount > 1000
   or total_amount < -100
   or total_amount > 1500
   or passenger_count < 0
   or passenger_count > 8
   or dropoff_datetime < pickup_datetime
