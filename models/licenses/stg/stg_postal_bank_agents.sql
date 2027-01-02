select
    "郵便局名" as post_office_name,
    {{ presence('"所管"') }} as supervising_authority,
    {{ presence('"許可番号"') }} as registration_number,
    {{ to_date('"許可年月日"') }} as registration_date,
    "個人" as is_individual,
    {{ presence('"銀行代理業者名"') }} as agent_name,
    {{ presence('"法人番号"') }} as legal_entity_number,
    {{ presence('"代表等電話番号"') }} as telephone,
    case when "個人" then {{ postal_code('"郵便番号"') }} end as post_office_postal_code,
    case when "個人" then {{ presence('"本店等所在地"') }} end as post_office_address,
    case when not "個人" then {{ postal_code('"郵便番号"') }} end as agent_postal_code,
    case when not "個人" then {{ presence('"本店等所在地"') }} end as agent_address,
    {{ presence('"所属銀行名"') }} as affiliated_institutions,
    {{ to_date('"時点"') }} as as_of,
    "取得元" as source_url
from {{ ref('raw_postal_bank_agents') }}
