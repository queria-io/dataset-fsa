{{ config(alias='businesses') }}

select * exclude (marked_columns, mark_conditions)
from {{ ref('stg_licenses') }}
order by list_name, supervising_authority, registration_date, registration_number, name
