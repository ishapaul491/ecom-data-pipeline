"""Step 4: simulate "tomorrow's data" to prove the pipeline is incremental + idempotent.
It (a) changes the city of 5 customers, (b) updates 10 order statuses, (c) adds 200 new orders.
Run: python src/simulate_changes.py   then   python run_pipeline.py
"""
import random

import pandas as pd

random.seed(99)

cust = pd.read_csv("data/raw/customers.csv", dtype=str)
cust.loc[cust["customer_id"].isin([str(i) for i in range(1, 6)]), "city"] = "Hyderabad"
cust.to_csv("data/raw/customers.csv", index=False)

orders = pd.read_csv("data/raw/orders.csv", dtype=str)
orders.loc[orders["order_id"].isin([str(i) for i in range(1, 11)]), "status"] = "DELIVERED"

start = int(orders["order_id"].astype(int).max()) + 1
new = pd.DataFrame({
    "order_id": [str(start + i) for i in range(200)],
    "customer_id": [str(random.randint(1, 1000)) for _ in range(200)],
    "product_id": [str(random.randint(1, 50)) for _ in range(200)],
    "quantity": [str(random.randint(1, 5)) for _ in range(200)],
    "order_date": [f"2025-01-{random.randint(1, 28):02d}" for _ in range(200)],
    "status": ["PLACED"] * 200,
})
pd.concat([orders, new]).to_csv("data/raw/orders.csv", index=False)
print("Changed 5 customers, updated 10 orders, added 200 new orders")
