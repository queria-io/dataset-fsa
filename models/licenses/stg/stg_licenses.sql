select
    "一覧" as list_name,
    {{ presence('"所管"') }} as supervising_authority,
    {{ presence('"業態"') }} as institution_type,
    {{ presence('"番号"') }} as registration_number,
    {{ to_date('"年月日"') }} as registration_date,
    {{ presence('"業者名"') }} as name,
    {{ presence('"法人番号"') }} as legal_entity_number,
    "個人" as is_individual,
    -- Excel が数値にした郵便番号は、先頭の 0 とハイフンが落ちている
    case
        when regexp_full_match("郵便番号", '\d{5,7}') then regexp_replace(lpad("郵便番号", 7, '0'), '^(\d{3})', '\1-')
        else regexp_replace({{ presence('"郵便番号"') }}, '^(\d{3})\D(\d{4})$', '\1-\2')
    end as postal_code,
    {{ presence('"所在地"') }} as address,
    {{ presence('"電話番号"') }} as telephone,
    {{ presence('"所属"') }} as affiliated_institutions,
    {{ presence('"備考"') }} as remarks,
    {{ to_date('"時点"') }} as as_of,
    "○の列" as marked_columns,
    {{ presence('"○の条件"') }} as mark_conditions,
    "取得元" as source_url
from {{ ref('raw_licenses') }}
