select * from {{ source('bronze', 'source_table') }}
