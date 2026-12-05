"""Step 3 + 4: Gold layer = star schema in DuckDB (SQL), loaded incrementally.

  dim_customer : SCD Type 2 (keeps history when a customer's city/email/name changes)
  dim_product  : full refresh (small table)
  fact_orders  : upsert by order_id (safe to rerun, picks up new + changed orders)

Run: python src/gold.py
"""
import logging
from pathlib import Path

import duckdb

log = logging.getLogger("pipeline")

DB_PATH = "data/gold/warehouse.duckdb"
SILVER = Path("data/silver")


def connect(db_path: str = DB_PATH) -> duckdb.DuckDBPyConnection:
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    return duckdb.connect(db_path)


def register_silver(con, silver_dir: Path = SILVER):
    """Expose silver parquet files as views so we can query them with plain SQL."""
    for t in ("customers", "products", "orders"):
        path = (Path(silver_dir) / f"{t}.parquet").as_posix()
        con.execute(f"CREATE OR REPLACE VIEW silver_{t} AS SELECT * FROM read_parquet('{path}')")


# ---------------- dim_customer : SCD Type 2 ----------------
def load_dim_customer(con):
    con.execute("""
        CREATE TABLE IF NOT EXISTS dim_customer (
            customer_key BIGINT,      -- surrogate key (one per VERSION of a customer)
            customer_id  INTEGER,     -- natural/business key
            name         VARCHAR,
            email        VARCHAR,
            city         VARCHAR,
            signup_date  DATE,
            valid_from   DATE,
            valid_to     DATE,
            is_current   BOOLEAN
        )
    """)
    # 1) find brand-new customers AND customers whose tracked attributes changed
    con.execute("""
        CREATE OR REPLACE TEMP TABLE customers_to_load AS
        SELECT s.*
        FROM silver_customers s
        LEFT JOIN dim_customer d
               ON s.customer_id = d.customer_id AND d.is_current
        WHERE d.customer_id IS NULL
           OR s.name  IS DISTINCT FROM d.name
           OR s.email IS DISTINCT FROM d.email
           OR s.city  IS DISTINCT FROM d.city
    """)
    # 2) close the old version of the changed customers
    con.execute("""
        UPDATE dim_customer
        SET valid_to = current_date, is_current = FALSE
        WHERE is_current
          AND customer_id IN (SELECT customer_id FROM customers_to_load)
    """)
    # 3) insert the new version as the current row
    base = con.execute("SELECT COALESCE(MAX(customer_key), 0) FROM dim_customer").fetchone()[0]
    con.execute(f"""
        INSERT INTO dim_customer
        SELECT {int(base)} + ROW_NUMBER() OVER (ORDER BY customer_id),
               customer_id, name, email, city,
               CAST(signup_date AS DATE),
               current_date, DATE '9999-12-31', TRUE
        FROM customers_to_load
    """)
    n = con.execute("SELECT COUNT(*) FROM customers_to_load").fetchone()[0]
    log.info("gold dim_customer: %d new/changed versions inserted", n)


# ---------------- dim_product : full refresh ----------------
def load_dim_product(con):
    con.execute("""
        CREATE OR REPLACE TABLE dim_product AS
        SELECT product_id, product_name, category, price FROM silver_products
    """)
    log.info("gold dim_product refreshed")


# ---------------- fact_orders : idempotent upsert ----------------
def load_fact_orders(con):
    con.execute("""
        CREATE TABLE IF NOT EXISTS fact_orders (
            order_id     INTEGER,
            customer_id  INTEGER,
            product_id   INTEGER,
            quantity     INTEGER,
            order_date   DATE,
            status       VARCHAR,
            unit_price   DOUBLE,
            total_amount DOUBLE
        )
    """)
    con.execute("BEGIN TRANSACTION")
    try:
        # delete-then-insert inside one transaction = upsert; rerunning never duplicates rows
        con.execute("DELETE FROM fact_orders WHERE order_id IN (SELECT order_id FROM silver_orders)")
        con.execute("""
            INSERT INTO fact_orders
            SELECT o.order_id, o.customer_id, o.product_id, o.quantity,
                   CAST(o.order_date AS DATE), o.status,
                   p.price, o.quantity * p.price
            FROM silver_orders o
            JOIN dim_product p ON o.product_id = p.product_id
        """)
        con.execute("COMMIT")
    except Exception:
        con.execute("ROLLBACK")
        raise
    n = con.execute("SELECT COUNT(*) FROM fact_orders").fetchone()[0]
    log.info("gold fact_orders total rows=%d", n)


def build_gold(db_path: str = DB_PATH, silver_dir: Path = SILVER):
    con = connect(db_path)
    register_silver(con, silver_dir)
    load_dim_customer(con)
    load_dim_product(con)
    load_fact_orders(con)
    con.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    build_gold()
