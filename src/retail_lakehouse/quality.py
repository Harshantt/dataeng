from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone

import duckdb

from retail_lakehouse.config import ProjectPaths, ensure_directories


@dataclass(frozen=True)
class QualityCheck:
    name: str
    query: str
    expected: int = 0


CHECKS = [
    QualityCheck(
        name="orders_have_known_customers",
        query="""
            SELECT COUNT(*)
            FROM fact_orders o
            LEFT JOIN dim_customers c USING (customer_id)
            WHERE c.customer_id IS NULL
        """,
    ),
    QualityCheck(
        name="order_items_have_known_products",
        query="""
            SELECT COUNT(*)
            FROM fact_order_items i
            LEFT JOIN dim_products p USING (product_id)
            WHERE p.product_id IS NULL
        """,
    ),
    QualityCheck(
        name="order_items_have_positive_quantity",
        query="SELECT COUNT(*) FROM fact_order_items WHERE quantity <= 0",
    ),
    QualityCheck(
        name="order_items_have_non_negative_revenue",
        query="SELECT COUNT(*) FROM fact_order_items WHERE line_total < 0",
    ),
    QualityCheck(
        name="customers_have_unique_ids",
        query="""
            SELECT COUNT(*)
            FROM (
                SELECT customer_id
                FROM dim_customers
                GROUP BY 1
                HAVING COUNT(*) > 1
            )
        """,
    ),
    QualityCheck(
        name="gold_daily_revenue_is_populated",
        query="SELECT CASE WHEN COUNT(*) = 0 THEN 1 ELSE 0 END FROM gold_daily_revenue",
    ),
]


def run_quality_checks(paths: ProjectPaths) -> dict[str, object]:
    ensure_directories(paths)
    conn = duckdb.connect(str(paths.warehouse_path), read_only=True)
    results = []
    for check in CHECKS:
        observed = int(conn.execute(check.query).fetchone()[0])
        results.append(
            {
                **asdict(check),
                "observed": observed,
                "passed": observed == check.expected,
            }
        )
    conn.close()

    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "warehouse": str(paths.warehouse_path),
        "passed": all(result["passed"] for result in results),
        "checks": results,
    }
    paths.quality_report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report
