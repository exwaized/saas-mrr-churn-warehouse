select
    p.payment_id,
    p.subscription_id,
    s.customer_id,
    s.plan_id,
    p.payment_date,
    p.amount,
    p.status
from {{ ref('stg_payments') }} p
join {{ ref('stg_subscriptions') }} s on p.subscription_id = s.subscription_id
