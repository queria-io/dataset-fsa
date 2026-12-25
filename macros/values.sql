{# 空欄と「－」だけの値を NULL にする #}
{% macro presence(column) -%}
nullif(regexp_replace({{ column }}, '^[-‐―－ー]$', ''), '')
{%- endmacro %}

{# 「平成19年9月30日」と「2007-09-30」を日付にする。空欄と「－」は NULL、読めない値はエラーにする #}
{% macro to_date(column) -%}
case
    when {{ column }} like '%年%' then make_date(
        case left({{ column }}, 2) when '令和' then 2018 when '平成' then 1988 when '昭和' then 1925 end
        + cast(replace(regexp_extract({{ column }}, '^..(.+?)年', 1), '元', '1') as integer),
        cast(regexp_extract({{ column }}, '年(\d+)月', 1) as integer),
        cast(regexp_extract({{ column }}, '月(\d+)日', 1) as integer)
    )
    else cast({{ presence(column) }} as date)
end
{%- endmacro %}
