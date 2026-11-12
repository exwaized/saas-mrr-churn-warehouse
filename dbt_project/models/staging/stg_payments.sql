select
    payment_id,
    subscription_id,
    cast(payment_date as date) as payment_date,
    cast(amount as decimal(10, 2)) as amount,
    status
from {{ ref('payments') }}
