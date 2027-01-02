-- 個人の名前と電話番号は載せない。個人の行には郵便局、法人の行には法人の所在地がある
select post_office_name, post_office_address, agent_address
from {{ ref('licenses_postal_bank_agents') }}
where is_individual <> (agent_name is null)
    or (is_individual and coalesce(telephone, legal_entity_number, agent_postal_code, agent_address) is not null)
    or is_individual <> (post_office_address is not null)
    or is_individual = (agent_address is not null)
    or as_of is null
