import json, time, secrets, subprocess
from pathlib import Path
from statistics import median
from decimal import Decimal
import pandas as pd
ROOT=Path(__file__).resolve().parent
data=ROOT/"data"
def psql(sql):
    cmd=["docker","compose","-f","warehouse.yaml","exec","-T","db","psql","-X","-qAt","-v","ON_ERROR_STOP=1","-U","retail"]
    return subprocess.run(cmd,input=sql,encoding="utf8",capture_output=True,cwd=ROOT,check=True).stdout

def benchmark():
    bench=json.loads((data/"spark-bench.json").read_text())
    times=[]
    for _ in range(4):
        start=time.perf_counter()
        df=pd.read_parquet(data/"curated",columns=["month","kind"])
        counts=df.loc[df.kind=="sale"].groupby("month",observed=True).size().sort_index().to_dict()
        times.append(time.perf_counter()-start)
        assert counts==bench["counts"]
    result={"pandas":times,"spark":bench["seconds"],"pandas_version":pd.__version__}
    print("Médianes après chauffe",median(times[1:]),median(bench["seconds"][1:]))
    (data/"benchmark.json").write_text(json.dumps(result,indent=2))

def load():
    secret=ROOT/".db-pass"
    if not secret.exists():
        secret.write_text(secrets.token_urlsafe(32))
    subprocess.run(["docker","compose","-f","warehouse.yaml","up","-d","--wait"],cwd=ROOT,check=True)
    tables={
        "monthly":"month text primary key,sale_lines bigint,invoices bigint,gross_gbp numeric",
        "regions":"month text,country text,lines bigint,orders bigint,gross numeric,units bigint,primary key(month,country)",
        "products":"sku text primary key,product text,units bigint,gross numeric",
        "segments":"segment int primary key,customers bigint,days numeric,orders numeric,spend numeric,gross numeric"}
    sql="BEGIN;\n"
    for table,definition in tables.items():
        file,=(data/table).glob("part-*.csv")
        sql+=f"CREATE TABLE IF NOT EXISTS {table} ({definition}); TRUNCATE {table};\n"
        sql+=f"COPY {table} FROM STDIN WITH (FORMAT csv, HEADER true);\n"+file.read_text().rstrip("\n")+"\n\\.\n"
    sql+="""
DO $$ BEGIN
IF (SELECT count(*) FROM monthly) <> 25 OR (SELECT sum(sale_lines) FROM monthly) <> 1019654
OR EXISTS (SELECT 1 FROM monthly m LEFT JOIN (SELECT month,sum(lines) n,sum(gross) g FROM regions GROUP BY month) r USING(month)
WHERE r.n IS DISTINCT FROM m.sale_lines OR abs(r.g-m.gross_gbp)>0.20)
OR (SELECT sum(customers) FROM segments) IS NULL
THEN RAISE EXCEPTION 'Contrôle agrégats'; END IF;
END $$;
COMMIT;
"""
    try: psql(sql)
    except subprocess.CalledProcessError as e: raise RuntimeError(e.stderr)
    print(psql("SELECT count(*),sum(sale_lines),sum(gross_gbp) FROM monthly;"))

if __name__=="__main__":
    benchmark()
    load()
