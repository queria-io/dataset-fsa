-- 登録番号は、同じ一覧の中で重ならない
select list_name, registration_number
from {{ ref('licenses_businesses') }}
where registration_number is not null
group by all
having count(*) > 1
