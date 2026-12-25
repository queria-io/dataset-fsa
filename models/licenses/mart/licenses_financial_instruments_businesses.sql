{{ config(alias='financial_instruments_businesses') }}

{% set flags = {
    'is_type_1': '第一種',
    'is_type_2': '第二種',
    'is_investment_advisory': '投資助言・代理業',
    'is_investment_management': '投資運用業',
    'handles_securities': '有価証券関連業',
    'handles_electronic_public_offerings': '電子募集取扱業務',
    'operates_electronic_trading_platform': '電子取引基盤運営業務',
    'handles_tokenized_securities': '電子記録移転有価証券表示権利等取扱業務',
    'operates_pts': 'PTS業務',
    'is_special_operator': '特別金融商品取引業者',
    'is_jsda_member': '日本証券業協会',
    'is_ffaj_member': '金融先物取引業協会',
    'is_type_2_association_member': '第二種金融商品取引業協会',
    'is_investment_management_association_member': '資産運用業協会',
    'is_jvcea_member': '日本暗号資産等取引業協会',
    'is_jsto_member': '日本STO協会',
} %}
select
    registration_number,
    registration_date,
    supervising_authority,
    name,
    legal_entity_number,
    is_individual,
    {% for column, label in flags.items() -%}
    list_contains(marked_columns, '{{ label }}') as {{ column }},
    {% endfor -%}
    mark_conditions as conditions,
    as_of,
    source_url
from {{ ref('stg_licenses') }}
where list_name = '金融商品取引業者'
order by supervising_authority, registration_date, registration_number
