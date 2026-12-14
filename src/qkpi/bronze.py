"""Step 2/3: land the generated source extract in bronze, unchanged, plus the planted-problem manifest."""
from datetime import datetime, timezone

from qkpi.generate import generate

SOURCE_TABLES = ["production_orders", "inspections", "scrap", "customer_complaints"]


def load_bronze(engine, seed=42):
    engine.create_schemas()
    tables, manifest = generate(seed)
    ingested = datetime.now(timezone.utc).replace(tzinfo=None)
    for name, df in tables.items():
        # Bronze keeps every source row and column as delivered; only an ingest timestamp is added.
        engine.write(df.assign(_ingested_at=ingested), f"{{catalog}}.qkpi_bronze.{name}")
    engine.write(manifest, "{catalog}.qkpi_quality.planted_problems")
    return {name: len(df) for name, df in tables.items()}, len(manifest)
