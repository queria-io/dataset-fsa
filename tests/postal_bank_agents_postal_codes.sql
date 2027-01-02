-- 郵便番号は「123-4567」の形。Excel で落ちた先頭の 0 とハイフンが戻っている
select post_office_name, post_office_postal_code, agent_postal_code
from {{ ref('licenses_postal_bank_agents') }}
where not regexp_full_match(coalesce(post_office_postal_code, agent_postal_code), '\d{3}-\d{4}')
