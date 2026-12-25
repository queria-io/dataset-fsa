select
    case left("年度", 2) when '令和' then 2018 when '平成' then 1988 end
    + cast(replace(regexp_extract("年度", '^..(.+)年度$', 1), '元', '1') as integer) as fiscal_year,
    {{ to_date('"公表日"') }} as announced_date,
    {{ presence('"業態1"') }} as sector,
    {{ presence('"業態2"') }} as business_type,
    {{ presence('"金融機関等名"') }} as name,
    {{ presence('"法人番号"') }} as legal_entity_number,
    "個人" as is_individual,
    {{ presence('"根拠法令"') }} as governing_law,
    {{ presence('"処分の種類"') }} as action_type,
    {{ presence('"処分の内容"') }} as action_detail,
    {{ presence('"主たる処分原因"') }} as main_cause,
    {{ presence('"主たる契機"') }} as main_trigger,
    case "解除の有無" when '済' then true when '未' then false end as is_lifted,
    "取得元" as source_url
from {{ ref('raw_actions') }}
