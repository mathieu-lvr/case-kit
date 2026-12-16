-- mart (dimension): one row per brand = its CURRENT import health.
-- This is the table an ops person opens every morning.
with last_run as (
    select * from {{ ref('fct_import_runs') }} where recency_rank = 1
),

last_success as (
    select brand_id, max(started_at) as last_success_at
    from {{ ref('fct_import_runs') }}
    where status = 'success'
    group by brand_id
),

now_ as (
    -- "now" = the most recent run in the data, so the fake dataset stays coherent
    select max(started_at) + interval 4 hour as now_at from {{ ref('fct_import_runs') }}
)

select
    b.brand_id,
    b.brand_name,
    b.platform,
    b.segment,
    b.account_manager,
    b.catalog_size,
    l.started_at                                                    as last_run_at,
    l.status                                                        as last_status,
    l.error_message                                                 as last_error,
    l.rows_valid                                                    as last_rows_valid,
    l.volume_vs_baseline,
    l.measurement_rate,
    s.last_success_at,
    date_diff('hour', s.last_success_at, n.now_at)                  as hours_since_success,
    case
        when date_diff('hour', s.last_success_at, n.now_at) > {{ var('stale_after_hours') }}
             and coalesce(l.status, '') <> 'failed'                 then 'stale'
        when l.is_failed                                            then 'failed'
        when l.is_volume_drop                                       then 'volume_drop'
        when l.is_measurement_drop                                  then 'measurement_drop'
        else 'ok'
    end                                                             as alert_type,
    case
        when date_diff('hour', s.last_success_at, n.now_at) > {{ var('stale_after_hours') }}
             and coalesce(l.status, '') <> 'failed'
            then 'No import for ' || date_diff('hour', s.last_success_at, n.now_at) || ' h: check the feed schedule on the client side'
        when l.is_failed and l.error_message ilike '%401%'
            then 'Expired token: ask the client for a new API key'
        when l.is_failed and l.error_message ilike '%404%'
            then 'Feed URL changed: ask the client for the new URL'
        when l.is_failed
            then 'Import failed (' || l.error_message || '): retry, then escalate to tech'
        when l.is_volume_drop
            then 'Only ' || cast(round(100 * l.volume_vs_baseline) as integer) || ' % of the usual volume: partial feed? Do NOT deactivate the missing products'
        when l.is_measurement_drop
            then 'Only ' || cast(round(100 * l.measurement_rate) as integer) || ' % of products with measurements: size recommendation degraded'
        else 'OK'
    end                                                             as suggested_action
from {{ ref('stg_brands') }} b
left join last_run l using (brand_id)
left join last_success s using (brand_id)
cross join now_ n
