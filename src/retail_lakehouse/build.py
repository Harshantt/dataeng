from __future__ import annotations

from pathlib import Path

import duckdb

from retail_lakehouse.config import PipelineConfig, ProjectPaths, ensure_directories, sql_path


def _latest_landing_run(paths: ProjectPaths) -> Path:
    runs = sorted([path for path in paths.landing_dir.iterdir() if path.is_dir()])
    if not runs:
        raise FileNotFoundError("No landing data found. Run the generate command first.")
    return runs[-1]


def _copy_table_to_parquet(
    conn: duckdb.DuckDBPyConnection,
    table_name: str,
    output_dir: Path,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{table_name}.parquet"
    conn.execute(f"COPY {table_name} TO '{sql_path(output_path)}' (FORMAT PARQUET)")


def build_lakehouse(config: PipelineConfig, paths: ProjectPaths) -> None:
    del config
    ensure_directories(paths)
    run_dir = _latest_landing_run(paths)
    conn = duckdb.connect(str(paths.warehouse_path))

    customers = sql_path(run_dir / "customers.csv")
    products = sql_path(run_dir / "products.csv")
    orders = sql_path(run_dir / "orders.csv")
    order_items = sql_path(run_dir / "order_items.csv")
    page_events = sql_path(run_dir / "page_events.jsonl")

    conn.execute(f"""
        CREATE OR REPLACE TABLE bronze_customers AS
        SELECT * FROM read_csv_auto('{customers}', HEADER = true);
    """)
    conn.execute(f"""
        CREATE OR REPLACE TABLE bronze_products AS
        SELECT * FROM read_csv_auto('{products}', HEADER = true);
    """)
    conn.execute(f"""
        CREATE OR REPLACE TABLE bronze_orders AS
        SELECT * FROM read_csv_auto('{orders}', HEADER = true);
    """)
    conn.execute(f"""
        CREATE OR REPLACE TABLE bronze_order_items AS
        SELECT * FROM read_csv_auto('{order_items}', HEADER = true);
    """)
    conn.execute(f"""
        CREATE OR REPLACE TABLE bronze_page_events AS
        SELECT * FROM read_json_auto('{page_events}');
    """)

    conn.execute("""
        CREATE OR REPLACE TABLE dim_customers AS
        SELECT
            customer_id::INTEGER AS customer_id,
            first_name::VARCHAR AS first_name,
            last_name::VARCHAR AS last_name,
            email::VARCHAR AS email,
            region::VARCHAR AS region,
            signup_date::DATE AS signup_date,
            loyalty_tier::VARCHAR AS loyalty_tier
        FROM bronze_customers;
    """)
    conn.execute("""
        CREATE OR REPLACE TABLE dim_products AS
        SELECT
            product_id::INTEGER AS product_id,
            sku::VARCHAR AS sku,
            product_name::VARCHAR AS product_name,
            category::VARCHAR AS category,
            unit_cost::DOUBLE AS unit_cost,
            unit_price::DOUBLE AS unit_price,
            active::BOOLEAN AS active
        FROM bronze_products;
    """)
    conn.execute("""
        CREATE OR REPLACE TABLE fact_orders AS
        SELECT
            order_id::INTEGER AS order_id,
            customer_id::INTEGER AS customer_id,
            order_ts::TIMESTAMP AS order_ts,
            channel::VARCHAR AS channel,
            region::VARCHAR AS region,
            status::VARCHAR AS status
        FROM bronze_orders;
    """)
    conn.execute("""
        CREATE OR REPLACE TABLE fact_order_items AS
        SELECT
            order_id::INTEGER AS order_id,
            line_number::INTEGER AS line_number,
            product_id::INTEGER AS product_id,
            quantity::INTEGER AS quantity,
            unit_price::DOUBLE AS unit_price,
            discount_pct::DOUBLE AS discount_pct,
            line_total::DOUBLE AS line_total
        FROM bronze_order_items;
    """)
    conn.execute("""
        CREATE OR REPLACE TABLE fact_page_events AS
        SELECT
            event_id::INTEGER AS event_id,
            customer_id::INTEGER AS customer_id,
            event_ts::TIMESTAMP AS event_ts,
            event_type::VARCHAR AS event_type,
            channel::VARCHAR AS channel,
            session_id::VARCHAR AS session_id
        FROM bronze_page_events;
    """)

    conn.execute("""
        CREATE OR REPLACE TABLE gold_daily_revenue AS
        SELECT
            CAST(o.order_ts AS DATE) AS order_date,
            o.channel,
            o.region,
            COUNT(DISTINCT o.order_id) AS orders,
            COUNT(DISTINCT o.customer_id) AS customers,
            ROUND(SUM(i.line_total), 2) AS gross_revenue,
            ROUND(SUM(i.line_total - (i.quantity * p.unit_cost)), 2) AS gross_margin
        FROM fact_orders o
        JOIN fact_order_items i USING (order_id)
        JOIN dim_products p USING (product_id)
        WHERE o.status = 'completed'
        GROUP BY 1, 2, 3
        ORDER BY 1, 2, 3;
    """)
    conn.execute("""
        CREATE OR REPLACE TABLE gold_product_performance AS
        SELECT
            p.category,
            p.product_id,
            p.product_name,
            COUNT(DISTINCT i.order_id) AS orders,
            SUM(i.quantity) AS units_sold,
            ROUND(SUM(i.line_total), 2) AS revenue,
            ROUND(SUM(i.line_total - (i.quantity * p.unit_cost)), 2) AS margin
        FROM fact_order_items i
        JOIN fact_orders o USING (order_id)
        JOIN dim_products p USING (product_id)
        WHERE o.status = 'completed'
        GROUP BY 1, 2, 3
        ORDER BY revenue DESC;
    """)
    conn.execute("""
        CREATE OR REPLACE TABLE gold_customer_lifetime_value AS
        SELECT
            c.customer_id,
            c.region,
            c.loyalty_tier,
            COUNT(DISTINCT o.order_id) AS completed_orders,
            ROUND(COALESCE(SUM(i.line_total), 0), 2) AS lifetime_revenue,
            MAX(CAST(o.order_ts AS DATE)) AS last_order_date
        FROM dim_customers c
        LEFT JOIN fact_orders o
            ON c.customer_id = o.customer_id
            AND o.status = 'completed'
        LEFT JOIN fact_order_items i USING (order_id)
        GROUP BY 1, 2, 3
        ORDER BY lifetime_revenue DESC;
    """)
    conn.execute("""
        CREATE OR REPLACE TABLE gold_channel_funnel AS
        SELECT
            CAST(event_ts AS DATE) AS event_date,
            channel,
            COUNT(*) FILTER (WHERE event_type = 'view') AS views,
            COUNT(*) FILTER (WHERE event_type = 'search') AS searches,
            COUNT(*) FILTER (WHERE event_type = 'add_to_cart') AS add_to_carts,
            COUNT(*) FILTER (WHERE event_type = 'checkout') AS checkouts,
            COUNT(*) FILTER (WHERE event_type = 'purchase') AS purchases
        FROM fact_page_events
        GROUP BY 1, 2
        ORDER BY 1, 2;
    """)

    layers = {
        "bronze": [
            "bronze_customers",
            "bronze_products",
            "bronze_orders",
            "bronze_order_items",
            "bronze_page_events",
        ],
        "silver": [
            "dim_customers",
            "dim_products",
            "fact_orders",
            "fact_order_items",
            "fact_page_events",
        ],
        "gold": [
            "gold_daily_revenue",
            "gold_product_performance",
            "gold_customer_lifetime_value",
            "gold_channel_funnel",
        ],
    }
    for layer, tables in layers.items():
        for table in tables:
            _copy_table_to_parquet(conn, table, paths.lakehouse_dir / layer)

    conn.close()
