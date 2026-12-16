-- staging: 1:1 with the source, typing and renaming only
select
    cast(run_id as integer)                     as run_id,
    cast(brand_id as integer)                   as brand_id,
    cast(started_at as timestamp)               as started_at,
    cast(finished_at as timestamp)              as finished_at,
    lower(status)                               as status,
    nullif(trim(error_message), '')             as error_message,
    cast(rows_received as integer)              as rows_received,
    cast(rows_valid as integer)                 as rows_valid,
    cast(rows_with_measurements as integer)     as rows_with_measurements,
    cast(rows_with_price as integer)            as rows_with_price
from {{ ref('import_runs') }}
