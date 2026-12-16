-- mart (fact): one row per import run, with its alert flags.
select
    r.run_id,
    r.brand_id,
    b.brand_name,
    b.platform,
    b.segment,
    b.account_manager,
    r.started_at,
    cast(r.started_at as date)                                  as run_date,
    r.status,
    r.error_message,
    r.rows_received,
    r.rows_valid,
    r.valid_rate,
    r.measurement_rate,
    r.volume_vs_baseline,
    r.duration_s,
    r.recency_rank,
    r.status = 'failed'                                         as is_failed,
    coalesce(r.volume_vs_baseline < 1 - {{ var('volume_drop_threshold') }}, false)
        and r.status = 'success'                                as is_volume_drop,
    coalesce(r.measurement_rate < {{ var('measurement_rate_min') }}, false)
        and r.status = 'success'                                as is_measurement_drop
from {{ ref('int_import_runs_vs_baseline') }} r
join {{ ref('stg_brands') }} b using (brand_id)
