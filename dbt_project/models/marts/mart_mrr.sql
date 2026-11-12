-- Monthly Recurring Revenue by plan: MRR is driven by which subscriptions
-- were active during the month, not by whether their payment actually
-- succeeded (that's churn/collections risk, tracked separately in
-- fact_payments / mart_churn).
with months as (
    select cast(unnest(generate_series(
        date '2025-01-01', date '2025-10-01', interval '1 month'
    )) as date) as month_start
),
subs as (
    select
        subscription_id,
        plan_id,
        start_date,
        coalesce(end_date, date '2025-12-31') as effective_end_date
    from {{ ref('stg_subscriptions') }}
),
active_subs_by_month as (
    select
        m.month_start,
        s.plan_id,
        s.subscription_id
    from months m
    join subs s
        on s.start_date <= (m.month_start + interval '1 month' - interval '1 day')
        and s.effective_end_date >= m.month_start
)
select
    a.month_start,
    a.plan_id,
    p.plan_name,
    count(distinct a.subscription_id) as active_subscriptions,
    count(distinct a.subscription_id) * p.monthly_price as mrr
from active_subs_by_month a
join {{ ref('stg_plans') }} p on a.plan_id = p.plan_id
group by a.month_start, a.plan_id, p.plan_name, p.monthly_price
order by a.month_start, a.plan_id
