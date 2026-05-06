with trips as (
    select * from {{ ref('stg_nyc_taxi_trips') }}
),

zones as (
    select * from {{ ref('stg_taxi_zones') }}
),

pickup_summary as (
    select
        'pickup' as location_role,
        trips.pickup_location_id as location_id,
        zones.borough,
        zones.zone,
        zones.service_zone,
        count(*) as total_trips,
        sum(trips.fare_amount) as total_fare_amount,
        avg(trips.fare_amount) as avg_fare_amount,
        avg(trips.trip_distance) as avg_trip_distance
    from trips
    left join zones on trips.pickup_location_id = zones.location_id
    group by trips.pickup_location_id, zones.borough, zones.zone, zones.service_zone
),

dropoff_summary as (
    select
        'dropoff' as location_role,
        trips.dropoff_location_id as location_id,
        zones.borough,
        zones.zone,
        zones.service_zone,
        count(*) as total_trips,
        sum(trips.fare_amount) as total_fare_amount,
        avg(trips.fare_amount) as avg_fare_amount,
        avg(trips.trip_distance) as avg_trip_distance
    from trips
    left join zones on trips.dropoff_location_id = zones.location_id
    group by trips.dropoff_location_id, zones.borough, zones.zone, zones.service_zone
)

select * from pickup_summary
union all
select * from dropoff_summary
