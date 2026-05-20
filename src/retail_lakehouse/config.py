from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field


class PipelineConfig(BaseModel):
    run_date: date = Field(default_factory=date.today)
    seed: int = 42
    customers: int = 750
    products: int = 120
    orders: int = 3500
    days: int = 45
    channels: list[str] = Field(default_factory=lambda: ["web", "mobile", "marketplace"])
    regions: list[str] = Field(
        default_factory=lambda: ["north", "south", "east", "west", "central"]
    )


class ProjectPaths(BaseModel):
    root: Path
    landing_dir: Path
    lakehouse_dir: Path
    warehouse_path: Path
    quality_report: Path


def project_root() -> Path:
    return Path(__file__).resolve().parents[2]


def load_config(config_path: Path | None = None) -> PipelineConfig:
    path = config_path or project_root() / "configs" / "pipeline.yml"
    if not path.exists():
        return PipelineConfig()
    with path.open("r", encoding="utf-8") as handle:
        payload: dict[str, Any] = yaml.safe_load(handle) or {}
    return PipelineConfig.model_validate(payload)


def load_paths(root: Path | None = None) -> ProjectPaths:
    base = root or project_root()
    return ProjectPaths(
        root=base,
        landing_dir=base / "data" / "landing",
        lakehouse_dir=base / "data" / "lakehouse",
        warehouse_path=base / "warehouse" / "retail.duckdb",
        quality_report=base / "artifacts" / "quality_report.json",
    )


def ensure_directories(paths: ProjectPaths) -> None:
    for path in [
        paths.landing_dir,
        paths.lakehouse_dir,
        paths.warehouse_path.parent,
        paths.quality_report.parent,
    ]:
        path.mkdir(parents=True, exist_ok=True)


def sql_path(path: Path) -> str:
    return path.resolve().as_posix().replace("'", "''")
