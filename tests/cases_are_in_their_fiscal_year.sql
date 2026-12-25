select fiscal_year, announced_date, action_type
from {{ ref('administrative_actions_cases') }}
where fiscal_year is null or action_type is null
    or announced_date not between make_date(fiscal_year, 4, 1) and make_date(fiscal_year + 1, 3, 31)
