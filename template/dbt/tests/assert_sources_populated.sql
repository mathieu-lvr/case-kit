-- Guard: fail the build if a source arrives empty, instead of producing an empty dashboard.
select 'brands' as source_name from (select count(*) as n from {{ ref('stg_brands') }}) where n = 0
union all
select 'import_runs' from (select count(*) as n from {{ ref('stg_import_runs') }}) where n = 0
