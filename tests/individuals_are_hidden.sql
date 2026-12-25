-- 個人の名前・所在地・電話番号は載せない。名前が無いのは個人の行だけ
select list_name, name from {{ ref('licenses_businesses') }}
where is_individual <> (name is null) or (is_individual and coalesce(postal_code, address, telephone) is not null)
union all
select business_type, name from {{ ref('administrative_actions_cases') }}
where is_individual <> (name is null)
