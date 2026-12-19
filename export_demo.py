from pathlib import Path
import csv,json
root=Path(__file__).resolve().parent
def export(name,cols):
    with next((root/'data'/name).glob('part-*.csv')).open(encoding='utf8') as f:
        return [[row[c] for c in cols] for row in csv.DictReader(f)]
# Export public limité à des agrégats commerciaux.
rows=export('regions',['month','country','lines','orders','gross'])
assert sum(int(r[2]) for r in rows)==1019654
out={'regions':sorted(rows),'segments':export('segments',['customers','days','orders','spend']),
     'products':export('products',['product','units'])[:5]}
(root/'demo'/'results.json').write_text(json.dumps(out,ensure_ascii=False,separators=(',',':')),encoding='utf8')
