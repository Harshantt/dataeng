# Retail Lakehouse Accelerator

An end-to-end data engineering project built around a high-value retail analytics use case: ingest online commerce events, model them into a lakehouse, validate data quality, and publish gold marts for revenue, product, and customer analytics.

The project is intentionally practical. It runs locally with Python and DuckDB, while the repo also includes a modern platform layer with Docker Compose, Dagster, dbt, MinIO, Redpanda, and Postgres so you can grow it into a fuller production-style architecture.

## Use Case

Retail teams need trusted answers to questions like:

- What is daily revenue by channel and region?
- Which products are driving margin and repeat purchases?
- Which customers should receive retention campaigns?
- Are incoming order and clickstream events complete, valid, and fresh?

This project simulates that workflow from raw data generation through curated analytics tables.

## Modern Stack

- Python: pipeline code, synthetic event generation, data quality checks
- DuckDB: local analytical warehouse and SQL execution engine
- Parquet: lakehouse storage format for bronze, silver, and gold layers
- dbt: analytics engineering models and tests
- Dagster: asset-based orchestration
- Redpanda: Kafka-compatible streaming layer for future event ingestion
- MinIO: S3-compatible object storage for local lakehouse experiments
- Postgres: metadata store for orchestration and services
- Docker Compose: local platform services

## Architecture

```text
Synthetic commerce events
        |
        v
data/landing/YYYY-MM-DD/*.csv + *.jsonl
        |
        v
Bronze tables in DuckDB + Parquet exports
        |
        v
Silver dimensions and facts
        |
        v
Gold analytics marts
        |
        v
Quality report + dbt/Dagster-ready assets
```

## Quick Start

Create and activate a virtual environment:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -e ".[dev,orchestration]"
```

Run the full local pipeline:

```powershell
python -m retail_lakehouse.pipeline all
```

The pipeline writes:

- raw landing files to `data/landing/`
- DuckDB warehouse to `warehouse/retail.duckdb`
- Parquet lakehouse exports to `data/lakehouse/`
- quality report to `artifacts/quality_report.json`

Optional platform services:

```powershell
docker compose up -d
```

## Pipeline Commands

```powershell
python -m retail_lakehouse.pipeline generate
python -m retail_lakehouse.pipeline build
python -m retail_lakehouse.pipeline quality
python -m retail_lakehouse.pipeline all
```

## Data Layers

Bronze tables preserve landing data with minimal normalization:

- `bronze_customers`
- `bronze_products`
- `bronze_orders`
- `bronze_order_items`
- `bronze_page_events`

Silver tables enforce business-friendly types and relationships:

- `dim_customers`
- `dim_products`
- `fact_orders`
- `fact_order_items`
- `fact_page_events`

Gold marts answer business questions directly:

- `gold_daily_revenue`
- `gold_product_performance`
- `gold_customer_lifetime_value`
- `gold_channel_funnel`

## dbt

The `dbt/` folder contains a DuckDB profile and starter marts. After running the Python build once:

```powershell
cd dbt
dbt deps
dbt build --profiles-dir .
```

## Dagster

Dagster assets are in `orchestration/dagster_project/`. Start the UI with:

```powershell
dagster dev -f orchestration/dagster_project/definitions.py
```

## Project Layout

```text
.
├── configs/                  # pipeline config
├── data/                     # local landing and lakehouse outputs
├── dbt/                      # analytics engineering project
├── orchestration/            # Dagster assets
├── scripts/                  # convenience scripts
├── src/retail_lakehouse/     # pipeline package
├── tests/                    # unit tests
├── docker-compose.yml        # local platform services
├── pyproject.toml            # dependencies and tooling
└── README.md
```

## Extension Ideas

- Publish generated events to Redpanda and consume them into bronze.
- Store Parquet outputs in MinIO using S3 paths.
- Add Apache Iceberg or Delta Lake for table format experiments.
- Add OpenLineage for lineage capture.
- Add a BI semantic layer with Evidence, Superset, or Metabase.
