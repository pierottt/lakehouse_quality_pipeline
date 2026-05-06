-- Metabase seed SQL cards for the lakehouse quality pipeline.
-- Create one native SQL question per block, then add the questions to a dashboard.

-- 1. Total trips by day
select
    pickup_date,
    total_trips
from mart.mart_daily_trip_summary
order by pickup_date;

-- 2. Total fare revenue by day
select
    pickup_date,
    total_fare_amount
from mart.mart_daily_trip_summary
order by pickup_date;

-- 3. Average fare and average trip distance
select
    pickup_date,
    avg_fare_amount,
    avg_trip_distance
from mart.mart_daily_trip_summary
order by pickup_date;

-- 4. Trips by payment type
select
    payment_type,
    payment_type_name,
    total_trips,
    total_fare_amount
from mart.mart_payment_type_summary
order by total_trips desc;

-- 5. Data quality pass/fail status by pipeline run
select
    pipeline_run_id,
    source_dataset_period,
    great_expectations_status,
    raw_row_count,
    staging_row_count,
    mart_row_count,
    run_started_at,
    run_ended_at
from metadata.pipeline_runs
order by run_started_at desc;

-- 6. Latest successful pipeline run timestamp
select
    max(run_ended_at) as latest_successful_pipeline_run_at
from metadata.pipeline_runs
where ingestion_status = 'success'
  and dbt_status = 'success'
  and great_expectations_status = 'success';
