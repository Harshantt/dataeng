from dagster import Definitions

from orchestration.dagster_project.retail_assets import retail_assets

defs = Definitions(assets=retail_assets)
