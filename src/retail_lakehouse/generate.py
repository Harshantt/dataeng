from __future__ import annotations

import csv
import json
import random
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from pathlib import Path

from retail_lakehouse.config import PipelineConfig, ProjectPaths, ensure_directories


@dataclass(frozen=True)
class GeneratedFiles:
    customers: Path
    products: Path
    orders: Path
    order_items: Path
    page_events: Path


FIRST_NAMES = [
    "Aarav",
    "Diya",
    "Isha",
    "Kabir",
    "Mira",
    "Nisha",
    "Rohan",
    "Saanvi",
    "Vivaan",
    "Zara",
]

LAST_NAMES = [
    "Sharma",
    "Patel",
    "Mehta",
    "Rao",
    "Iyer",
    "Kapoor",
    "Das",
    "Khan",
    "Nair",
    "Singh",
]

CATEGORIES = ["apparel", "electronics", "home", "beauty", "sports", "grocery"]
EVENT_TYPES = ["view", "search", "add_to_cart", "checkout", "purchase"]


def _write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        raise ValueError(f"No rows supplied for {path}")
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def generate_landing_data(config: PipelineConfig, paths: ProjectPaths) -> GeneratedFiles:
    ensure_directories(paths)
    rng = random.Random(config.seed)
    run_dir = paths.landing_dir / config.run_date.isoformat()
    run_dir.mkdir(parents=True, exist_ok=True)

    customers = []
    for customer_id in range(1, config.customers + 1):
        created_days_ago = rng.randint(1, config.days * 3)
        customers.append(
            {
                "customer_id": customer_id,
                "first_name": rng.choice(FIRST_NAMES),
                "last_name": rng.choice(LAST_NAMES),
                "email": f"customer{customer_id}@example.com",
                "region": rng.choice(config.regions),
                "signup_date": (config.run_date - timedelta(days=created_days_ago)).isoformat(),
                "loyalty_tier": rng.choices(
                    ["bronze", "silver", "gold", "platinum"], weights=[45, 30, 18, 7]
                )[0],
            }
        )

    products = []
    for product_id in range(1, config.products + 1):
        category = rng.choice(CATEGORIES)
        unit_cost = round(rng.uniform(5, 220), 2)
        margin = rng.uniform(1.18, 1.85)
        products.append(
            {
                "product_id": product_id,
                "sku": f"{category[:3].upper()}-{product_id:05d}",
                "product_name": f"{category.title()} Item {product_id}",
                "category": category,
                "unit_cost": unit_cost,
                "unit_price": round(unit_cost * margin, 2),
                "active": rng.choice([True, True, True, False]),
            }
        )

    orders = []
    order_items = []
    start_ts = datetime.combine(config.run_date - timedelta(days=config.days), datetime.min.time())
    for order_id in range(1, config.orders + 1):
        order_ts = start_ts + timedelta(
            days=rng.randint(0, config.days),
            hours=rng.randint(0, 23),
            minutes=rng.randint(0, 59),
        )
        customer = rng.choice(customers)
        channel = rng.choice(config.channels)
        status = rng.choices(
            ["completed", "completed", "completed", "cancelled", "returned"],
            weights=[72, 10, 8, 6, 4],
        )[0]
        orders.append(
            {
                "order_id": order_id,
                "customer_id": customer["customer_id"],
                "order_ts": order_ts.isoformat(timespec="seconds"),
                "channel": channel,
                "region": customer["region"],
                "status": status,
            }
        )

        item_count = rng.randint(1, 5)
        sampled_products = rng.sample(products, k=item_count)
        for line_number, product in enumerate(sampled_products, start=1):
            quantity = rng.randint(1, 4)
            discount_pct = rng.choice([0, 0, 0, 5, 10, 15])
            unit_price = float(product["unit_price"])
            order_items.append(
                {
                    "order_id": order_id,
                    "line_number": line_number,
                    "product_id": product["product_id"],
                    "quantity": quantity,
                    "unit_price": unit_price,
                    "discount_pct": discount_pct,
                    "line_total": round(quantity * unit_price * (1 - discount_pct / 100), 2),
                }
            )

    page_events_path = run_dir / "page_events.jsonl"
    with page_events_path.open("w", encoding="utf-8") as handle:
        for event_id in range(1, config.orders * 3 + 1):
            customer = rng.choice(customers)
            event_ts = start_ts + timedelta(
                days=rng.randint(0, config.days),
                hours=rng.randint(0, 23),
                minutes=rng.randint(0, 59),
                seconds=rng.randint(0, 59),
            )
            event = {
                "event_id": event_id,
                "customer_id": customer["customer_id"],
                "event_ts": event_ts.isoformat(timespec="seconds"),
                "event_type": rng.choices(EVENT_TYPES, weights=[45, 25, 15, 10, 5])[0],
                "channel": rng.choice(config.channels),
                "session_id": f"sess-{rng.randint(10000, 99999)}",
            }
            handle.write(json.dumps(event) + "\n")

    files = GeneratedFiles(
        customers=run_dir / "customers.csv",
        products=run_dir / "products.csv",
        orders=run_dir / "orders.csv",
        order_items=run_dir / "order_items.csv",
        page_events=page_events_path,
    )

    _write_csv(files.customers, customers)
    _write_csv(files.products, products)
    _write_csv(files.orders, orders)
    _write_csv(files.order_items, order_items)

    manifest = {
        "run_date": config.run_date.isoformat(),
        "files": {key: str(value) for key, value in asdict(files).items()},
    }
    (run_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return files
