"""Fake data generator: catalog imports of e-commerce brands (the default example).

Why this example: the AI Ops role's month-1 goal is "a view of every client data
import, with alerts". The same skeleton adapts to any case: change the CSVs,
keep the layers staging -> intermediate -> marts.

Writes seeds/brands.csv and seeds/import_runs.csv, with anomalies injected on
purpose (failures, volume drops, missing measurements, stale feeds) so the
dashboard has something to show.

    python3 generate_fake_data.py            # deterministic (seed 42)
"""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)
HERE = Path(__file__).resolve().parent
SEEDS = HERE / "seeds"
SEEDS.mkdir(exist_ok=True)

PLATFORMS = ["shopify", "salesforce_cc", "magento", "custom_feed", "prestashop"]
SEGMENTS = ["luxury", "premium", "mass_market"]
NAMES = [
    "Maison Arlo", "Velours", "Nord Atelier", "Lune Paris", "Studio Kade", "Brume", "Oslo Knit",
    "Rive Gauche Co", "Atelier Sora", "Bleu Marin", "Cosmo Denim", "Fauve", "Linnea", "Morgane B",
    "Petit Pli", "Quartz", "Riviera Swim", "Selva", "Tisane", "Uma Studio", "Vesper", "Wilde",
    "Ysol", "Zephyr", "Amande", "Bastide", "Ciel", "Dune", "Etoile", "Flore", "Garance", "Hiver",
    "Iris", "Jade", "Kumo", "Lior", "Mira", "Nadia K", "Opale", "Perle",
]
END = datetime(2026, 12, 16, 6, 0)
DAYS = 30

brands = []
for i, name in enumerate(NAMES, start=1):
    brands.append({
        "brand_id": i,
        "brand_name": name,
        "platform": random.choice(PLATFORMS),
        "segment": random.choice(SEGMENTS),
        "catalog_size": random.choice([800, 1500, 3000, 6000, 12000]),
        "live_since": (END - timedelta(days=random.randint(40, 700))).date().isoformat(),
        "account_manager": random.choice(["Camille", "Hugo", "Lea", "Noah"]),
    })

# Anomaly scenarios, chosen to show each kind of alert at least once
FAILING = {3, 17}          # imports fail during the last days
VOLUME_DROP = {8, 25}      # the feed suddenly sends far fewer products
MEASURE_DROP = {12, 31}    # garment measurements disappear (key for sizing)
STALE = {21}               # the feed stops arriving at all
ERRORS = ["HTTP 401 Unauthorized (token expired)", "Timeout after 600s", "CSV parse error line 1",
          "HTTP 404 feed not found"]

runs = []
run_id = 0
for b in brands:
    size = b["catalog_size"]
    for d in range(DAYS, 0, -1):
        day = END - timedelta(days=d)
        if b["brand_id"] in STALE and d <= 3:
            continue
        run_id += 1
        started = day + timedelta(hours=2, minutes=random.randint(0, 50))
        received = int(size * random.uniform(0.97, 1.03))
        status, error = "success", ""
        measure_rate = random.uniform(0.86, 0.97)
        if b["brand_id"] in FAILING and d <= 2:
            status, error, received = "failed", random.choice(ERRORS), 0
        if b["brand_id"] in VOLUME_DROP and d <= 2:
            received = int(size * random.uniform(0.25, 0.45))
        if b["brand_id"] in MEASURE_DROP and d <= 3:
            measure_rate = random.uniform(0.05, 0.25)
        valid = int(received * random.uniform(0.95, 0.995)) if received else 0
        runs.append({
            "run_id": run_id,
            "brand_id": b["brand_id"],
            "started_at": started.isoformat(sep=" "),
            "finished_at": (started + timedelta(seconds=random.randint(40, 900))).isoformat(sep=" "),
            "status": status,
            "error_message": error,
            "rows_received": received,
            "rows_valid": valid,
            "rows_with_measurements": int(valid * measure_rate),
            "rows_with_price": int(valid * random.uniform(0.98, 1.0)),
        })


def write(name, rows):
    with open(SEEDS / name, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


write("brands.csv", brands)
write("import_runs.csv", runs)
print(f"seeds/brands.csv: {len(brands)} rows | seeds/import_runs.csv: {len(runs)} rows")
