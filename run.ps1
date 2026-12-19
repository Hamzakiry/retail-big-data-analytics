$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
docker compose up -d --scale worker=2
if ($LASTEXITCODE) { throw "Démarrage Docker impossible" }
docker compose exec -T driver /opt/spark/bin/spark-submit --master spark://master:7077 --conf spark.driver.host=driver --conf spark.driver.bindAddress=0.0.0.0 --conf spark.cores.max=2 --conf spark.sql.shuffle.partitions=8 --conf spark.sql.files.maxPartitionBytes=16777216 --conf spark.sql.session.timeZone=UTC /lab/audit.py
if ($LASTEXITCODE) { throw "Échec du traitement Spark" }
