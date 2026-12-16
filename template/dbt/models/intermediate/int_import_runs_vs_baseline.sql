-- intermediate: business logic. Each run compared to the brand's own recent "normal".
-- Decision: compare a brand to ITSELF (median of its previous successful runs),
-- not to a global threshold, because catalog sizes range from 800 to 12 000 products.
with runs as (
    select
        *,
        rows_valid::double / nullif(rows_received, 0)               as valid_rate,
        rows_with_measurements::double / nullif(rows_valid, 0)      as measurement_rate,
        date_diff('second', started_at, finished_at)                as duration_s
    from {{ ref('stg_import_runs') }}
),

baseline as (
    select
        r.run_id,
        median(p.rows_valid)            as baseline_rows_valid,
        median(p.measurement_rate)      as baseline_measurement_rate,
        count(p.run_id)                 as baseline_n_runs
    from runs r
    left join runs p
        on  p.brand_id = r.brand_id
        and p.status = 'success'
        and p.started_at <  r.started_at
        and p.started_at >= r.started_at - interval ({{ var('baseline_days') }}) day
    group by r.run_id
)

select
    runs.*,
    baseline.baseline_rows_valid,
    baseline.baseline_measurement_rate,
    baseline.baseline_n_runs,
    runs.rows_valid::double / nullif(baseline.baseline_rows_valid, 0) as volume_vs_baseline,
    row_number() over (partition by runs.brand_id order by runs.started_at desc) as recency_rank
from runs
left join baseline using (run_id)
