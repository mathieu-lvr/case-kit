-- Singular data-quality test: a run cannot have more valid rows than rows received.
-- A test returns the rows that BREAK the rule; 0 rows = pass.
select run_id, rows_received, rows_valid
from {{ ref('stg_import_runs') }}
where rows_valid > rows_received
