"""Étape 1. Lire les deux feuilles sans perdre les identifiants alphanumériques."""
from pathlib import Path
import csv
import hashlib
import urllib.request
import zipfile
from python_calamine import CalamineWorkbook

DATA = Path(__file__).resolve().parent / "data"
URL = "https://archive.ics.uci.edu/static/public/502/online+retail+ii.zip"
SHA = "572e36277c2390fbfde10664750731e0a86f55e33470d91919085f0408e67bfb"


def ident(value):
    # Excel représente parfois 489434 comme 489434.0, mais C489434 reste du texte.
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value).strip()


def main():
    DATA.mkdir(exist_ok=True)
    archive = DATA / "retail.zip"
    if not archive.exists():
        urllib.request.urlretrieve(URL, archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != SHA:
        raise ValueError("Archive différente de la version étudiée. Vérifier la source UCI.")
    with zipfile.ZipFile(archive) as z:
        workbook = CalamineWorkbook.from_path(z.extract("online_retail_II.xlsx", DATA))

    # On conserve le numéro de feuille pour détecter les chevauchements dans Spark.
    with (DATA / "lines.csv").open("w", encoding="utf8", newline="") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["sheet","invoice","sku","description","qty","sold_at","price","customer","country"])
        for idx, name in enumerate(workbook.sheet_names, 1):
            rows = workbook.get_sheet_by_name(name).iter_rows()
            if next(rows) != ["Invoice","StockCode","Description","Quantity","InvoiceDate","Price","Customer ID","Country"]:
                raise ValueError("Colonnes inattendues")
            first, last = "9999", ""
            for count, row in enumerate(rows, 1):
                invoice, sku, label, qty, when, price, customer, country = row
                stamp = when.isoformat(sep=" ")
                first, last = min(first, stamp), max(last, stamp)
                label = str(label).replace("\r"," ").replace("\n"," ")
                out.writerow([idx, ident(invoice), ident(sku), label, ident(qty), stamp, price, ident(customer), country])
            print(name, count, first, last)


if __name__ == "__main__":
    main()
