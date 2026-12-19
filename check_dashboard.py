from warehouse import psql
from streamlit.testing.v1 import AppTest
import pandas as pd
from decimal import Decimal

rfm=pd.read_parquet('data/rfm')
assert rfm.customer.nunique()==len(rfm)==5878
assert int(psql('SELECT sum(customers) FROM segments'))==len(rfm)
app=AppTest.from_file('dashboard.py',default_timeout=45).run()
assert not app.exception
assert len(app.tabs)==3
app.selectbox[0].select('France').run()
assert not app.exception
for metric,field in zip(app.metric[:3],['gross','orders','lines']):
    ref=Decimal(psql(f"SELECT sum({field}) FROM regions WHERE country='France'").strip())
    assert metric.value.replace(" ","").replace("£","")==str(round(ref)),metric.value
app.select_slider[0].set_range('2011-01','2011-06').run()
assert not app.exception
gross=Decimal(psql("SELECT sum(gross) FROM regions WHERE country='France' AND month BETWEEN '2011-01' AND '2011-06'").strip())
assert app.metric[0].value.replace(' ','').replace('£','')==str(round(gross))
print("OK : RFM, 3 onglets, France, janvier à juin 2011.")

