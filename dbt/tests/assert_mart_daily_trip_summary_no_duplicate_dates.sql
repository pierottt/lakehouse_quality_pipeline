select pickup_date
from {{ ref('mart_daily_trip_summary') }}
group by pickup_date
having count(*) > 1
