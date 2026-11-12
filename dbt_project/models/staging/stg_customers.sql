select
    customer_id,
    cast(signup_date as date) as signup_date,
    country,
    plan_at_signup
from {{ ref('customers') }}
