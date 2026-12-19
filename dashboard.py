import streamlit as st
import pandas as pd
import plotly.express as px
from io import StringIO
from warehouse import psql, data
import json

st.set_page_config(page_title="Retail Analytics | Hamza Kiry",layout="wide")
st.markdown("""
<style>
.stApp {background:white;color:#192f47}
.block-container{max-width:1380px;padding-top:3.3rem;padding-bottom:2rem}
h1,h2,h3{font-family:Georgia,serif!important;font-weight:normal!important;color:#162e4d!important}
h1{letter-spacing:-1px!important;font-size:2.5rem!important;padding:0 0 .3rem!important}
h3{font-size:1.35rem!important}
[data-testid="stMetric"]{background:#f8fafc;border-radius:5px;border:1px solid #dbe3ec;border-top:3px solid #2c5787;padding:14px 20px}
[data-testid="stMetricValue"]{font-variant-numeric:tabular-nums;font-size:1.75rem}
[data-testid="stCaptionContainer"] p{color:#516579}
[data-testid="stTabs"] button p{font-weight:600}
.retail-brand{font:600 12px Arial;letter-spacing:2px;color:#315780;border-bottom:1px solid #bdcad9;padding-bottom:13px;margin-bottom:8px}
@media(max-width:650px){.block-container{padding:3.2rem 1rem 2rem}h1{font-size:2rem!important}.retail-brand{letter-spacing:1px;font-size:10px}[data-testid="stTabs"] button p{font-size:12px}}
</style>
<div class="retail-brand">HAMZA KIRY &nbsp; / &nbsp; DATA ENGINEERING</div>
""",unsafe_allow_html=True)
@st.cache_data(ttl=300)
def read(name):
    assert name in {"monthly","regions","products","segments"}
    return pd.read_csv(StringIO(psql(f"COPY {name} TO STDOUT WITH CSV HEADER;")))

def fmt(v):
    return f"{v:,.0f}".replace(",", " ")

st.title("Retail Analytics")
st.caption("UCI Online Retail II  ·  Du 1er décembre 2009 au 9 décembre 2011  ·  Dernier mois incomplet")
regions=read("regions")
monthly=read("monthly").sort_values("month")
products=read("products")
segments=read("segments").sort_values("spend",ascending=False)
a,b,c=st.tabs(["Ventes","Profils clients","Qualité des données"])
with a:
    left,right=st.columns([1,2])
    country=left.selectbox("Marché",["Tous les marchés"]+sorted(regions.country.unique()))
    dates=monthly.month.tolist()
    lo,hi=right.select_slider("Période",dates,value=(dates[0],dates[-1]))
    df=monthly.rename(columns={"gross_gbp":"gross","invoices":"orders","sale_lines":"lines"}) if country=="Tous les marchés" else regions[regions.country==country]
    df=df.set_index("month").reindex(dates,fill_value=0).loc[lo:hi].reset_index(names="month")
    x,y,z=st.columns(3)
    x.metric("Ventes brutes",fmt(df.gross.sum())+" £",border=True)
    y.metric("Factures",fmt(df.orders.sum()),border=True)
    z.metric("Lignes de vente",fmt(df.lines.sum()),border=True)
    l,r=st.columns([1.6,1])
    with l:
        st.subheader("Ventes mensuelles")
        fig=px.bar(df,x="month",y="gross",labels={"month":"","gross":"GBP"},color_discrete_sequence=["#356596"])
        fig.update_xaxes(type="category",nticks=7)
        fig.update_traces(marker_line_width=0,hovertemplate="%{x}<br>%{y:,.2f} £<extra></extra>")
        fig.update_yaxes(gridcolor="#e5ebf1",rangemode="tozero")
        fig.update_layout(height=310,margin=dict(t=15,l=5,r=10,b=5))
        st.plotly_chart(fig,width="stretch",config={"displayModeBar":False})
    with r:
        st.subheader("Produits les plus vendus")
        st.caption("Top 5 mondial en unités · toutes périodes, hors filtres")
        for row in products.nlargest(5,"units").itertuples():
            st.progress(row.units/products.units.max(),text=f"{row.product}  ·  {fmt(row.units)}")
    st.download_button("Exporter la sélection",df.to_csv(index=False).encode(),"ventes.csv","text/csv")
    st.caption("Les avoirs sont séparés. Le classement porte sur les références commençant par un chiffre avec un libellé renseigné.")
with b:
    st.subheader("Récence, fréquence et montant")
    st.caption("Clients identifiés uniquement · toutes périodes et tous marchés · moyenne par client au 10 décembre 2011")
    for row in segments.itertuples():
        with st.container(border=True):
            st.markdown(f"**{'Achats récents' if row.days == segments.days.min() else 'Achats espacés'} · {fmt(row.customers)} clients**")
            for col,label,v in zip(st.columns(3),["Dernier achat","Factures","Dépense brute"],[f"{row.days:g} jours",row.orders,fmt(row.spend)+" £"]):
                col.metric(label,v)
    scores=json.loads((data/"kmeans.json").read_text())
    st.write("Silhouette MLlib · distance euclidienne au carré")
    st.write("   ·   ".join(f"k = {k} → {v:.3f}" for k,v in scores["scores"].items()))
    st.caption("Segmentation descriptive, sans prédiction de départ. Les profils ne changent pas avec le filtre des ventes.")
with c:
    st.subheader("Du fichier Excel aux ventes")
    audit=json.loads((data/"audit.json").read_text())
    for key,label in zip(["source","overlap","retained","excluded","credit","sale"],["Lignes des deux feuilles","Copies interfeuilles retirées","Lignes après rapprochement","Lignes exclues","Avoirs et corrections","Lignes de vente"]):
        name,value=st.columns([3,1])
        name.write(label)
        value.markdown("**"+fmt(audit[key])+"**")
    st.caption("Les feuilles contiennent les mêmes lignes du 1ᵉʳ au 9 décembre 2010. Une seule copie de cette période est retenue.")
st.markdown("[Daqing Chen · Online Retail II · UCI · CC BY 4.0](https://doi.org/10.24432/C5CG6D)")
