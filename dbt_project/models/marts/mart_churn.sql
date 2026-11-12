-- Cancellations per month, by the plan the customer was on when they cancelled.
select
    date_trunc('month', end_date) as month_start,
    plan_id,
    count(*) as cancellations
from {{ ref('stg_subscriptions') }}
where status = 'cancelled' and end_date is not null
group by date_trunc('month', end_date), plan_id
order by month_start, plan_id
