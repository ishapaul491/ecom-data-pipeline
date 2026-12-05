# E-commerce Data Pipeline (Bronze → Silver → Gold)

An end-to-end batch data pipeline built with **Python, pandas, SQL, DuckDB and Parquet**.
It ingests messy CSV files, cleans them, models them as a star schema, checks data quality
and can be rerun safely.

## Architecture

```
 raw CSVs ──► BRONZE (raw as text + audit cols, Parquet)
                 │  clean, dedupe, type, reject bad rows
                 ▼
              SILVER (clean Parquet)  ──► rejected rows (CSV)
                 │  SQL models, upsert, SCD Type 2
                 ▼
              GOLD (DuckDB star schema: fact_orders, dim_customer, dim_product)
                 │
                 ├─► data quality checks (fail the run if data is bad)
                 └─► analytics queries (window functions, CTEs)
```

## Features
- Medallion architecture (bronze / silver / gold)
- Data cleaning: duplicates, nulls, bad dates, negative quantities (rejects are saved, not lost)
- Star schema with **SCD Type 2** customer dimension
- **Idempotent, incremental** loads (rerun = no duplicates, changes are picked up)
- 7 automated data quality checks + pytest unit tests
- Logging and fail-fast orchestration

## Run it
```bash
pip install -r requirements.txt
python src/generate_data.py        # create messy raw data
python run_pipeline.py             # bronze -> silver -> gold -> quality checks
python src/run_queries.py          # analytics queries

python src/simulate_changes.py     # "tomorrow's data": new orders, status updates, customer moves
python run_pipeline.py             # rerun: only changes are applied, history is kept
pytest                             # unit tests
```

## Project layout
```
src/generate_data.py   fake data with deliberate problems
src/bronze_silver.py   ingestion + cleaning
src/gold.py            star schema, SCD2, upsert (SQL)
src/quality.py         data quality checks
src/run_queries.py     runs sql/analytics.sql
run_pipeline.py        orchestrator
tests/                 pytest tests
```
