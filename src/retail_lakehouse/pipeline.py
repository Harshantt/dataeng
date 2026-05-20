from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated

import typer

from retail_lakehouse.build import build_lakehouse
from retail_lakehouse.config import load_config, load_paths
from retail_lakehouse.generate import generate_landing_data
from retail_lakehouse.quality import run_quality_checks

app = typer.Typer(help="Retail lakehouse data engineering pipeline.")


def _context(config_path: Path | None) -> tuple:
    config = load_config(config_path)
    paths = load_paths()
    return config, paths


@app.command()
def generate(
    config_path: Annotated[
        Path | None,
        typer.Option("--config", "-c", help="Path to pipeline YAML config."),
    ] = None,
) -> None:
    """Generate synthetic retail landing files."""
    config, paths = _context(config_path)
    files = generate_landing_data(config, paths)
    typer.echo(f"Generated landing data for {config.run_date}:")
    for name, path in files.__dict__.items():
        typer.echo(f"  {name}: {path}")


@app.command()
def build(
    config_path: Annotated[
        Path | None,
        typer.Option("--config", "-c", help="Path to pipeline YAML config."),
    ] = None,
) -> None:
    """Build bronze, silver, and gold lakehouse tables."""
    config, paths = _context(config_path)
    build_lakehouse(config, paths)
    typer.echo(f"Built lakehouse in {paths.warehouse_path}")


@app.command()
def quality() -> None:
    """Run warehouse data quality checks."""
    paths = load_paths()
    report = run_quality_checks(paths)
    typer.echo(
        json.dumps(
            {"passed": report["passed"], "report": str(paths.quality_report)},
            indent=2,
        )
    )
    if not report["passed"]:
        raise typer.Exit(code=1)


@app.command(name="all")
def run_all(
    config_path: Annotated[
        Path | None,
        typer.Option("--config", "-c", help="Path to pipeline YAML config."),
    ] = None,
) -> None:
    """Run generation, build, and quality checks."""
    config, paths = _context(config_path)
    generate_landing_data(config, paths)
    build_lakehouse(config, paths)
    report = run_quality_checks(paths)
    typer.echo(
        json.dumps(
            {"passed": report["passed"], "report": str(paths.quality_report)},
            indent=2,
        )
    )
    if not report["passed"]:
        raise typer.Exit(code=1)


if __name__ == "__main__":
    app()
