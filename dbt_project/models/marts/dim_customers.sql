select
    c.customer_id,
    c.signup_date,
    c.country,
    c.plan_at_signup,
    count(distinct s.subscription_id) as total_subscriptions,
    max(case when s.status = 'active' then 1 else 0 end) = 1 as is_currently_active
from {{ ref('stg_customers') }} c
left join {{ ref('stg_subscriptions') }} s on c.customer_id = s.customer_id
group by c.customer_id, c.signup_date, c.country, c.plan_at_signup
