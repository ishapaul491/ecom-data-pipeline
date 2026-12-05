import pandas as pd

from bronze_silver import clean_customers, clean_orders
from gold import connect, load_dim_customer, register_silver


def _orders_df():
    # bronze gives us everything as text, so the tests do the same
    return pd.DataFrame({
        "order_id": ["1", "2", "2", "3", "4", "5"],
        "customer_id": ["10", "11", "11", None, "12", "13"],
        "product_id": ["1", "1", "1", "1", "1", "1"],
        "quantity": ["2", "1", "1", "1", "-1", "3"],
        "order_date": ["2024-01-01", "2024-01-02", "2024-01-02", "2024-01-03", "2024-01-04", "bad-date"],
        "status": ["PLACED"] * 6,
    })


def test_clean_orders_removes_duplicates_and_rejects_bad_rows():
    good, rejected = clean_orders(_orders_df())
    assert list(good["order_id"]) == [1, 2]          # 2 duplicates collapsed, rows 3,4,5 rejected
    assert len(rejected) == 3
    assert (good["quantity"] > 0).all()


def test_clean_customers_dedupes_and_fills_missing_email():
    df = pd.DataFrame({
        "customer_id": ["1", "1", "2"],
        "name": ["A", "A", "B"],
        "email": ["a@x.com", "a@x.com", None],
        "city": ["Kolkata", "Kolkata", "Pune"],
        "signup_date": ["2024-01-01"] * 3,
    })
    good, _ = clean_customers(df)
    assert len(good) == 2
    assert good.loc[good["customer_id"] == 2, "email"].iloc[0] == "unknown"


def test_scd2_keeps_history_when_city_changes(tmp_path):
    silver = tmp_path / "silver"
    silver.mkdir()
    # products/orders views are created by register_silver, so give it all three files
    pd.DataFrame({"product_id": [1], "product_name": ["P"], "category": ["C"], "price": [10.0]}) \
        .to_parquet(silver / "products.parquet")
    pd.DataFrame({"order_id": [1], "customer_id": [1], "product_id": [1], "quantity": [1],
                  "order_date": [pd.Timestamp("2024-01-01")], "status": ["PLACED"]}) \
        .to_parquet(silver / "orders.parquet")

    def write_customers(city):
        pd.DataFrame({"customer_id": [1], "name": ["A"], "email": ["a@x.com"], "city": [city],
                      "signup_date": [pd.Timestamp("2024-01-01")]}) \
            .to_parquet(silver / "customers.parquet")

    con = connect(str(tmp_path / "test.duckdb"))

    write_customers("Kolkata")
    register_silver(con, silver)
    load_dim_customer(con)
    load_dim_customer(con)                          # rerun with no change -> still 1 row (idempotent)
    assert con.execute("SELECT COUNT(*) FROM dim_customer").fetchone()[0] == 1

    write_customers("Mumbai")                       # customer moved city
    load_dim_customer(con)
    rows = con.execute("SELECT city, is_current FROM dim_customer ORDER BY customer_key").fetchall()
    assert rows == [("Kolkata", False), ("Mumbai", True)]
