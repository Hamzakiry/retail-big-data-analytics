"""Tables analytiques et classification RFM distribuée."""
import json, time
from pyspark.sql import SparkSession, DataFrame, functions as F

spark = SparkSession.builder.appName("Retail - RFM et controles").getOrCreate()
spark.sparkContext.setLogLevel("WARN")
src = "/data/curated"
report = {"version":spark.version, "seconds":[]}
# Même lecture, filtre et comptage que dans benchmark.py, sans cache explicite.
for n in range(4):
    start = time.perf_counter()
    rows = (spark.read.parquet(src).where("kind='sale'").groupBy("month")
            .count().orderBy("month").collect())
    report["seconds"].append(time.perf_counter()-start)
    report["counts"] = {r.month:r["count"] for r in rows}
with open("/data/spark-bench.json","w") as f:
    json.dump(report,f)
print("BENCH",report["seconds"],flush=True)
data = spark.read.parquet(src)
data.createOrReplaceTempView("retail")

def export(frame,name):
    frame.coalesce(1).write.mode("overwrite").option("header",True).option("escape",'"').csv("/data/"+name)

export(spark.sql("""
SELECT month,country,count(*) AS lines, count(distinct invoice) AS orders,
       round(sum(amount),2) AS gross, sum(qty) AS units
FROM retail WHERE kind='sale' GROUP BY month,country
"""),"regions")
export(spark.sql("""
SELECT sku,max(description) AS product,sum(qty) AS units,round(sum(amount),2) AS gross
FROM retail WHERE kind='sale' AND sku RLIKE '^[0-9]' AND description IS NOT NULL
GROUP BY sku ORDER BY units DESC,sku LIMIT 20
"""),"products")
customers = spark.sql("""
SELECT customer,datediff(date '2011-12-10',max(sold_at)) AS recency,
       count(distinct invoice) AS frequency,sum(amount) AS monetary
FROM retail WHERE kind='sale' AND customer IS NOT NULL GROUP BY customer
""").cache()
customers.createOrReplaceTempView("customers")
# Standardiser les logarithmes pour limiter le poids des très gros acheteurs.
features = spark.sql("""
SELECT *, (r-avg(r) over())/stddev_samp(r) over() AS zr,
(f-avg(f) over())/stddev_samp(f) over() AS zf,
(m-avg(m) over())/stddev_samp(m) over() AS zm
FROM (SELECT *,ln(1+recency) r,ln(1+frequency) f,ln(1+monetary) m FROM customers)
""")
# MLlib côté JVM pour réutiliser le moteur du cluster sans dépendances NumPy dans les workers.
ml = spark._jvm.org.apache.spark.ml
cols = spark.sparkContext._gateway.new_array(spark._jvm.java.lang.String,3)
for i,name in enumerate(["zr","zf","zm"]):
    cols[i]=name
assembler=ml.feature.VectorAssembler().setInputCols(cols).setOutputCol("features")
vectors=DataFrame(assembler.transform(features._jdf),spark).repartition(2).cache()
print("CLIENTS",vectors.count(),flush=True)
scores={}
models={}
for k in (2,3,4):
    model=ml.clustering.KMeans().setK(k).setSeed(42).setMaxIter(30).fit(vectors._jdf)
    scores[k]=ml.evaluation.ClusteringEvaluator().evaluate(model.transform(vectors._jdf))
    models[k]=model
    print("SILHOUETTE",k,scores[k],flush=True)
best=max(scores,key=scores.get)
assigned=DataFrame(models[best].transform(vectors._jdf),spark)
assigned.select("customer","recency","frequency","monetary","prediction").write.mode("overwrite").parquet("/data/rfm")
assigned.createOrReplaceTempView("assigned")
export(spark.sql("""
SELECT prediction AS segment,count(*) AS customers,round(avg(recency),1) AS days,
       round(avg(frequency),2) AS orders,round(avg(monetary),2) AS spend,
       round(sum(monetary),2) AS gross
FROM assigned GROUP BY prediction ORDER BY spend DESC
"""),"segments")
with open("/data/kmeans.json","w") as f:
    json.dump({"k":best,"scores":scores,"seed":42},f)
spark.stop()
