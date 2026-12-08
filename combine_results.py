from __future__ import annotations

import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
INPUTS = [ROOT / "results.csv", ROOT / "results_rest.csv", ROOT / "custom_results.csv"]
OUTPUT = ROOT / "results_all.csv"

rows = []

for path in INPUTS:
    if path.exists():
        with path.open(encoding="utf-8", newline="") as f:
            rows.extend(csv.DictReader(f))
            
if not rows:
    raise SystemExit("No result rows found.")
fields = list(dict.fromkeys(key for row in rows for key in row))

with OUTPUT.open("w", encoding="utf-8", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)
print(f"Combined {len(rows)} rows into {OUTPUT}")