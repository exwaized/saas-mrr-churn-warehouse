"""
Generates the raw SaaS subscription data this project models: customers,
subscriptions (with upgrades/cancellations), and payments (with a few
failed charges). Writes CSVs into dbt_project/seeds/, where `dbt seed`
loads them as the raw layer (standing in for "where raw.customers would
land after an EL tool like Fivetran/Airbyte").

Usage:
    python scripts/generate_seed_data.py
"""
import csv
import random
from datetime import date, timedelta
from pathlib import Path

from faker import Faker

random.seed(11)
Faker.seed(11)
fake = Faker()

SEEDS_DIR = Path(__file__).parent.parent / "dbt_project" / "seeds"
PLANS = {"starter": 9.00, "pro": 29.00, "business": 99.00}
COUNTRIES = ["US", "UK", "DE", "IN", "CA"]

N_CUSTOMERS = 150
START = date(2025, 1, 1)
END = date(2025, 10, 31)


def random_date(start: date, end: date) -> date:
    return start + timedelta(days=random.randint(0, (end - start).days))


customers, subscriptions, payments = [], [], []
sub_id = 1
pay_id = 1

for i in range(1, N_CUSTOMERS + 1):
    customer_id = f"C{i:04d}"
    signup_date = random_date(START, END)
    plan_at_signup = random.choices(
        list(PLANS.keys()), weights=[0.6, 0.3, 0.1]
    )[0]
    customers.append(
        {
            "customer_id": customer_id,
            "signup_date": signup_date.isoformat(),
            "country": random.choice(COUNTRIES),
            "plan_at_signup": plan_at_signup,
        }
    )

    # Each customer gets 1-2 subscription periods (plan changes / re-subs)
    current_start = signup_date
    current_plan = plan_at_signup
    n_periods = random.choices([1, 2], weights=[0.75, 0.25])[0]

    for period in range(n_periods):
        max_len = (END - current_start).days
        if max_len <= 0:
            break
        period_len = min(max_len, random.randint(30, 240))
        period_end_date = current_start + timedelta(days=period_len)

        status = "active" if period == n_periods - 1 and random.random() > 0.2 else "cancelled"
        this_sub_id = f"S{sub_id:05d}"
        sub_id += 1
        subscriptions.append(
            {
                "subscription_id": this_sub_id,
                "customer_id": customer_id,
                "plan_id": current_plan,
                "start_date": current_start.isoformat(),
                "end_date": "" if status == "active" else period_end_date.isoformat(),
                "status": status,
            }
        )

        # Monthly payments for the life of this subscription
        billing_date = current_start
        last_billing = period_end_date if status == "cancelled" else END
        while billing_date <= last_billing:
            pay_status = "succeeded" if random.random() > 0.04 else "failed"
            payments.append(
                {
                    "payment_id": f"P{pay_id:06d}",
                    "subscription_id": this_sub_id,
                    "payment_date": billing_date.isoformat(),
                    "amount": PLANS[current_plan],
                    "status": pay_status,
                }
            )
            pay_id += 1
            billing_date += timedelta(days=30)

        current_start = period_end_date + timedelta(days=1)
        if n_periods > 1 and period == 0:
            current_plan = random.choice(list(PLANS.keys()))


def write_csv(filename, rows, fieldnames):
    path = SEEDS_DIR / filename
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {path}")


write_csv("customers.csv", customers, ["customer_id", "signup_date", "country", "plan_at_signup"])
write_csv(
    "subscriptions.csv",
    subscriptions,
    ["subscription_id", "customer_id", "plan_id", "start_date", "end_date", "status"],
)
write_csv("payments.csv", payments, ["payment_id", "subscription_id", "payment_date", "amount", "status"])
