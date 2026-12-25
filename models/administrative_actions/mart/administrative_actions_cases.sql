{{ config(alias='cases') }}

select * from {{ ref('stg_actions') }}
order by announced_date, sector, business_type, name, action_type
