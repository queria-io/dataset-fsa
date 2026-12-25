-- 金融商品取引業者は、4 つの業務の種別のどれかに当てはまる
select registration_number
from {{ ref('licenses_financial_instruments_businesses') }}
where not (is_type_1 or is_type_2 or is_investment_advisory or is_investment_management)
