.PHONY: setup generate build quality pipeline test lint infra-up infra-down clean

setup:
	python -m venv .venv
	.venv/Scripts/python -m pip install --upgrade pip
	.venv/Scripts/pip install -e ".[dev,orchestration]"

generate:
	python -m retail_lakehouse.pipeline generate

build:
	python -m retail_lakehouse.pipeline build

quality:
	python -m retail_lakehouse.pipeline quality

pipeline:
	python -m retail_lakehouse.pipeline all

test:
	pytest

lint:
	ruff check .

infra-up:
	docker compose up -d

infra-down:
	docker compose down

clean:
	powershell -NoProfile -ExecutionPolicy Bypass -File scripts/clean.ps1
