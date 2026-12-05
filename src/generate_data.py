"""Step 1: generate fake e-commerce data WITH deliberate data problems.
Run: python src/generate_data.py
"""
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

random.seed(42)
RAW = Path("data/raw")
RAW.mkdir(parents=True, exist_ok=True)

CITIES = ["Kolkata", "Mumbai", "Delhi", "Bengaluru", "Pune", "Chennai"]
CATEGORIES = ["Electronics", "Fashion", "Home", "Books", "Beauty"]


def make_customers(n=1000):
    rows = [
        {
            "customer_id": i,
            "name": f"Customer {i}",
            "email": f"customer{i}@example.com",
            "city": random.choice(CITIES),
            "signup_date": (date(2023, 1, 1) + timedelta(days=random.randint(0, 700))).isoformat(),
        }
        for i in range(1, n + 1)
    ]
    df = pd.DataFrame(rows)
    df.loc[df.sample(30, random_state=1).index, "email"] = None          # missing emails
    df = pd.concat([df, df.sample(20, random_state=2)])                   # duplicate rows
    return df


def make_products(n=50):
    rows = [
        {
            "product_id": i,
            "product_name": f"Product {i}",
            "category": random.choice(CATEGORIES),
            "price": round(random.uniform(99, 4999), 2),
        }
        for i in range(1, n + 1)
    ]
    return pd.DataFrame(rows)


def make_orders(n=10000, n_customers=1000, n_products=50):
    rows = [
        {
            "order_id": i,
            "customer_id": random.randint(1, n_customers),
            "product_id": random.randint(1, n_products),
            "quantity": random.randint(1, 5),
            "order_date": (date(2024, 1, 1) + timedelta(days=random.randint(0, 364))).isoformat(),
            "status": random.choice(["PLACED", "SHIPPED", "DELIVERED", "CANCELLED"]),
        }
        for i in range(1, n + 1)
    ]
    df = pd.DataFrame(rows)
    df.loc[df.sample(50, random_state=3).index, "quantity"] = -1          # negative quantity
    df.loc[df.sample(40, random_state=4).index, "customer_id"] = None     # missing customer
    df.loc[df.sample(30, random_state=5).index, "order_date"] = "not-a-date"  # bad date
    df = pd.concat([df, df.sample(100, random_state=6)])                  # duplicate orders
    return df.sample(frac=1, random_state=7).reset_index(drop=True)


if __name__ == "__main__":
    make_customers().to_csv(RAW / "customers.csv", index=False)
    make_products().to_csv(RAW / "products.csv", index=False)
    make_orders().to_csv(RAW / "orders.csv", index=False)
    print("Raw files written to data/raw")
