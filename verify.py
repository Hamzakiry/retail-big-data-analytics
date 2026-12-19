"""Vérification indépendante, en Python standard, des sommes produites par Spark."""
import csv, json
from pathlib import Path
from decimal import Decimal, ROUND_HALF_UP
from collections import defaultdict, Counter

data = Path(__file__).resolve().parent / "data"
totals = defaultdict(Decimal)
invoices = defaultdict(set)
lines = Counter()
# Ici on prend la première feuille au lieu de la seconde pour les jours communs.
with (data/"lines.csv").open(encoding="utf8", newline="") as f:
    reader = csv.reader(f)
    next(reader)
    for sheet, invoice, sku, label, quantity, stamp, price, customer, country in reader:
        if sheet == "2" and stamp[:10] <= "2010-12-09":
            continue
        if int(quantity) <= 0 or Decimal(price) <= 0 or not invoice or invoice.upper().startswith("C"):
            continue
        month = stamp[:7]
        totals[month] += int(quantity)*Decimal(price)
        invoices[month].add(invoice)
        lines[month] += 1
with next((data/"monthly").glob("part-*.csv")).open() as f:
    rows = list(csv.DictReader(f))
assert len(rows) == len(totals) == 25
assert set(totals) == {r["month"] for r in rows}
for row in rows:
    m = row["month"]
    assert lines[m] == int(row["sale_lines"]), m
    assert len(invoices[m]) == int(row["invoices"]), m
    assert totals[m].quantize(Decimal(".01"), rounding=ROUND_HALF_UP) == Decimal(row["gross_gbp"]), m
audit = json.loads((data/"audit.json").read_text())
assert audit["retained"] == 1044848 and audit["sale"] == sum(lines.values())
print("25 mois vérifiés, 3 mesures par mois.")
