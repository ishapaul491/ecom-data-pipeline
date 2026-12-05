"""Step 5: data quality checks on the Gold layer. Raises if any check fails.
Run: python src/quality.py
"""
import logging

from gold import connect

log = logging.getLogger("pipeline")

CHECKS = {
    "fact_orders is not empty":
        "SELECT COUNT(*) = 0 FROM fact_orders",
    "no null keys in fact_orders":
        "SELECT COUNT(*) FROM fact_orders WHERE order_id IS NULL OR customer_id IS NULL OR product_id IS NULL",
    "order_id is unique":
        "SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM fact_orders",
    "quantity is always positive":
        "SELECT COUNT(*) FROM fact_orders WHERE quantity <= 0",
    "every order has a customer (referential integrity)":
        """SELECT COUNT(*) FROM fact_orders f
           LEFT JOIN dim_customer c ON f.customer_id = c.customer_id AND c.is_current
           WHERE c.customer_id IS NULL""",
    "every order has a product (referential integrity)":
        """SELECT COUNT(*) FROM fact_orders f
           LEFT JOIN dim_product p ON f.product_id = p.product_id
           WHERE p.product_id IS NULL""",
    "exactly one current row per customer (SCD2)":
        """SELECT COUNT(*) FROM (
               SELECT customer_id FROM dim_customer WHERE is_current
               GROUP BY customer_id HAVING COUNT(*) <> 1) t""",
}


def run_checks(db_path: str = "data/gold/warehouse.duckdb") -> None:
    """Each check query returns 0 / FALSE when the data is healthy."""
    con = connect(db_path)
    failures = []
    for name, sql in CHECKS.items():
        bad = con.execute(sql).fetchone()[0]
        ok = not bad
        log.info("quality %-55s %s", name, "PASS" if ok else "FAIL")
        if not ok:
            failures.append(name)
    con.close()
    if failures:
        raise ValueError(f"Data quality checks failed: {failures}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    run_checks()
