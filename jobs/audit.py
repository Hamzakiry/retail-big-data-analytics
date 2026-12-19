"""TP 1. Contrôler les lignes, isoler le chevauchement, calculer les ventes mensuelles."""
from pyspark.sql import SparkSession, functions as F
import json, os
DATA = os.environ.get("RETAIL_DATA", "/data")

spark = SparkSession.builder.appName("Retail - Audit et ventes mensuelles").getOrCreate()
spark.sparkContext.setLogLevel("WARN")

# 1. Le numéro de facture peut contenir une lettre. Un prix est un décimal exact.
schema = """sheet INT, invoice STRING, sku STRING, description STRING, qty INT,
            sold_at TIMESTAMP, price DECIMAL(18,5), customer STRING, country STRING"""
raw = (spark.read.option("header", True).option("escape", '"')
       .option("mode", "FAILFAST").schema(schema).csv(f"{DATA}/lines.csv").cache())
print("Partitions de lecture", raw.rdd.getNumPartitions(), flush=True)
raw.groupBy("sheet").agg(F.count("*"), F.min("sold_at"), F.max("sold_at")).show()
n = raw.count()
assert n == 1067371, "Le fichier source a changé"

# 2. Comparer les mêmes colonnes dans le même ordre, sans le numéro de feuille.
overlap = raw.filter("sold_at >= '2010-12-01' AND sold_at < '2010-12-10'")
a = overlap.filter("sheet=1").drop("sheet")
b = overlap.filter("sheet=2").drop("sheet")
matched = a.intersectAll(b).cache()
common = matched.count()
matched.unpersist()
assert common == a.count() == b.count() and common > 0, "Chevauchement à examiner"
print("Lignes communes", common, flush=True)

# 3. On peut maintenant garder seulement la deuxième feuille pendant ces neuf jours.
base = raw.filter("sheet=2 OR sold_at < '2010-12-01'")
kind = (F.when(F.col("price").isNull() | (F.col("price") <= 0) |
               F.col("qty").isNull() | (F.col("qty") == 0) |
               F.col("invoice").isNull(), "excluded")
        .when((F.col("qty") < 0) | F.upper("invoice").startswith("C"), "credit")
        .otherwise("sale"))
lines = (base.withColumn("kind", kind)
         .withColumn("amount", F.col("qty") * F.col("price"))
         .withColumn("month", F.date_format("sold_at", "yyyy-MM")))
# La zone Parquet est entièrement régénérée à chaque lancement du TP.
lines.write.mode("overwrite").partitionBy("month").parquet(f"{DATA}/curated")
raw.unpersist()
clean = spark.read.parquet(f"{DATA}/curated")
counts = {r.kind:r["count"] for r in clean.groupBy("kind").count().collect()}
assert sum(counts.values()) + common == n
clean.createOrReplaceTempView("retail")
# 4. Une facture peut contenir plusieurs lignes : les compter séparément.
monthly = spark.sql("""
 SELECT month, COUNT(*) AS sale_lines, COUNT(DISTINCT invoice) AS invoices,
        ROUND(SUM(amount), 2) AS gross_gbp
 FROM retail WHERE kind='sale' GROUP BY month ORDER BY month
""")
monthly.show(30)
assert monthly.count() == 25
monthly.coalesce(1).write.mode("overwrite").option("header",True).csv(f"{DATA}/monthly")
report = dict(source=n, overlap=common, retained=sum(counts.values()), **counts)
with open(f"{DATA}/audit.json", "w") as f:
    json.dump(report, f, indent=2)
print("AUDIT", report, flush=True)
spark.stop()
