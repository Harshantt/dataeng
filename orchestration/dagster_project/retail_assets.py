from dagster import AssetExecutionContext, asset

from retail_lakehouse.build import build_lakehouse
from retail_lakehouse.config import load_config, load_paths
from retail_lakehouse.generate import generate_landing_data
from retail_lakehouse.quality import run_quality_checks


@asset(group_name="landing")
def synthetic_retail_landing(context: AssetExecutionContext) -> dict[str, str]:
    config = load_config()
    paths = load_paths()
    files = generate_landing_data(config, paths)
    payload = {name: str(path) for name, path in files.__dict__.items()}
    context.log.info(payload)
    return payload


@asset(group_name="lakehouse", deps=[synthetic_retail_landing])
def duckdb_lakehouse(context: AssetExecutionContext) -> str:
    config = load_config()
    paths = load_paths()
    build_lakehouse(config, paths)
    context.log.info("Warehouse built at %s", paths.warehouse_path)
    return str(paths.warehouse_path)


@asset(group_name="quality", deps=[duckdb_lakehouse])
def warehouse_quality_report(context: AssetExecutionContext) -> dict:
    paths = load_paths()
    report = run_quality_checks(paths)
    context.log.info("Quality report written to %s", paths.quality_report)
    if not report["passed"]:
        raise ValueError("One or more quality checks failed.")
    return report


retail_assets = [synthetic_retail_landing, duckdb_lakehouse, warehouse_quality_report]
