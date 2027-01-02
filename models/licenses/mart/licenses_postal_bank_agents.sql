{{ config(alias='postal_bank_agents') }}

select *
from {{ ref('stg_postal_bank_agents') }}
order by supervising_authority, post_office_name, post_office_address, agent_name
