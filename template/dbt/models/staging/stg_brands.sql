-- staging: 1:1 with the source, typing and renaming only
select
    cast(brand_id as integer)       as brand_id,
    trim(brand_name)                as brand_name,
    lower(platform)                 as platform,
    lower(segment)                  as segment,
    cast(catalog_size as integer)   as catalog_size,
    cast(live_since as date)        as live_since,
    account_manager
from {{ ref('brands') }}
