"""Step 2: Bronze (raw as-is) and Silver (cleaned) layers.
Run: python src/bronze_silver.py
"""
import logging
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("pipeline")

RAW, BRONZE, SILVER = Path("data/raw"), Path("data/bronze"), Path("data/silver")
for p in (BRONZE, SILVER):
    p.mkdir(parents=True, exist_ok=True)

TABLES = ["customers", "products", "orders"]


# ---------- BRONZE: keep data exactly as received + audit columns ----------
def to_bronze(table: str) -> pd.DataFrame:
    df = pd.read_csv(RAW / f"{table}.csv", dtype=str)  # read everything as text, no guessing
    df["_ingested_at"] = datetime.now(timezone.utc).isoformat()
    df["_source_file"] = f"{table}.csv"
    df.to_parquet(BRONZE / f"{table}.parquet", index=False)
    log.info("bronze %-10s rows=%d", table, len(df))
    return df


# ---------- SILVER: clean, type, dedupe, reject bad rows ----------
def clean_customers(df):
    df = df.drop_duplicates(subset="customer_id").copy()
    df["customer_id"] = df["customer_id"].astype(int)
    df["signup_date"] = pd.to_datetime(df["signup_date"], errors="coerce")
    df["email"] = df["email"].fillna("unknown")
    return df, df.iloc[0:0]  # no rejects for customers


def clean_products(df):
    df = df.copy()
    df["product_id"] = df["product_id"].astype(int)
    df["price"] = pd.to_numeric(df["price"], errors="coerce")
    return df, df.iloc[0:0]


def clean_orders(df):
    df = df.drop_duplicates(subset="order_id").copy()
    df["order_id"] = df["order_id"].astype(int)
    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")

    bad = df["customer_id"].isna() | df["order_date"].isna() | (df["quantity"] <= 0)
    rejected, good = df[bad].copy(), df[~bad].copy()
    rejected["_reject_reason"] = "null customer / bad date / non-positive quantity"

    good["customer_id"] = good["customer_id"].astype(float).astype(int)
    good["product_id"] = good["product_id"].astype(int)
    good["quantity"] = good["quantity"].astype(int)
    return good, rejected


CLEANERS = {"customers": clean_customers, "products": clean_products, "orders": clean_orders}


def to_silver(table: str, bronze_df: pd.DataFrame):
    good, rejected = CLEANERS[table](bronze_df)
    good = good.drop(columns=["_ingested_at", "_source_file"], errors="ignore")
    good.to_parquet(SILVER / f"{table}.parquet", index=False)
    if len(rejected):
        rejected.to_csv(SILVER / f"{table}_rejected.csv", index=False)
    log.info("silver %-10s in=%d clean=%d rejected=%d",
             table, len(bronze_df), len(good), len(rejected))


if __name__ == "__main__":
    for t in TABLES:
        to_silver(t, to_bronze(t))
    log.info("Bronze + Silver complete")
