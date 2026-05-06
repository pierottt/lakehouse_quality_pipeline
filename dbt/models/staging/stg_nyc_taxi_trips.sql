with source as (
    select * from {{ source('raw_taxi', 'yellow_taxi_trips') }}
),

renamed as (
    select
        cast(trip_id as text) as trip_id,
        cast(vendor_id as integer) as vendor_id,
        cast(pickup_datetime as timestamp) as pickup_datetime,
        cast(dropoff_datetime as timestamp) as dropoff_datetime,
        cast(date_trunc('day', cast(pickup_datetime as timestamp)) as date) as pickup_date,
        cast(passenger_count as integer) as passenger_count,
        cast(trip_distance as numeric(12, 3)) as trip_distance,
        cast(rate_code_id as integer) as rate_code_id,
        cast(store_and_fwd_flag as text) as store_and_fwd_flag,
        cast(pickup_location_id as integer) as pickup_location_id,
        cast(dropoff_location_id as integer) as dropoff_location_id,
        cast(payment_type as integer) as payment_type,
        case cast(payment_type as integer)
            when 1 then 'credit_card'
            when 2 then 'cash'
            when 3 then 'no_charge'
            when 4 then 'dispute'
            when 5 then 'unknown'
            when 6 then 'voided_trip'
            else 'unknown'
        end as payment_type_name,
        cast(fare_amount as numeric(12, 2)) as fare_amount,
        cast(extra as numeric(12, 2)) as extra_amount,
        cast(mta_tax as numeric(12, 2)) as mta_tax,
        cast(tip_amount as numeric(12, 2)) as tip_amount,
        cast(tolls_amount as numeric(12, 2)) as tolls_amount,
        cast(improvement_surcharge as numeric(12, 2)) as improvement_surcharge,
        cast(total_amount as numeric(12, 2)) as total_amount,
        cast(congestion_surcharge as numeric(12, 2)) as congestion_surcharge,
        cast(airport_fee as numeric(12, 2)) as airport_fee,
        cast(source_year as integer) as source_year,
        cast(source_month as integer) as source_month,
        cast(loaded_at as timestamp) as loaded_at
    from source
)

select *
from renamed
where pickup_datetime is not null
  and dropoff_datetime is not null
  and dropoff_datetime >= pickup_datetime
  and pickup_datetime >= make_date(source_year, source_month, 1)
  and pickup_datetime < make_date(source_year, source_month, 1) + interval '1 month'
  and trip_distance between 0 and 500
  and fare_amount between -100 and 1000
  and total_amount between -100 and 1500
  and passenger_count between 0 and 8
