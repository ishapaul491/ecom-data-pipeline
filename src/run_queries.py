"""Step 3: run the analytics queries in sql/analytics.sql and print results.
Run: python src/run_queries.py
"""
import re

import duckdb

con = duckdb.connect("data/gold/warehouse.duckdb", read_only=True)
text = open("sql/analytics.sql", encoding="utf-8").read()

for block in [b.strip() for b in text.split(";") if b.strip()]:
    title = re.search(r"-- name: (.*)", block).group(1)
    sql = "\n".join(l for l in block.splitlines() if not l.startswith("-- name:"))
    print(f"\n=== {title} ===")
    print(con.execute(sql).df().to_string(index=False))
