"""Rapport figé de l'exécution du 19 décembre 2026."""
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.pagesizes import A4
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit
import csv, pathlib
for code,name in [('A','arial'),('B','arialbd')]:
    pdfmetrics.registerFont(TTFont(code,'C:/Windows/Fonts/'+name+'.ttf'))
c=Canvas('Retail_Analytics_Hamza_Kiry.pdf',pagesize=A4)
c.setTitle('Retail Analytics | Hamza Kiry')
c.setAuthor('Hamza Kiry')
navy='#102942';teal='#007764';grey='#425973';bg='#edf4f6'
def box(x,y,w,h,col):
    c.setFillColor(col);c.rect(x,y,w,h,stroke=0,fill=1)
def text(x,y,s,size=11,font='A',col=navy):
    c.setFillColor(col);c.setFont(font,size);c.drawString(x,y,s)
def page(n,k,title):
    global y
    if n>1: c.showPage()
    box(0,832,596,10,teal)
    text(42,793,'HAMZA KIRY     /     RETAIL ANALYTICS',10,'B',teal)
    text(431,793,'19 DÉCEMBRE 2026',10,'B',grey)
    text(42,745,k.upper(),10,'B',teal)
    text(42,706,title,25,'B')
    box(42,53,510,1,bg)
    text(42,32,'INGÉNIERIE IA ET BIG DATA     /     PROJET PERSONNEL',9,'B',grey)
    text(499,32,f'0{n}   /   06',9,'B',teal)
    y=672
def p(s):
    global y
    for line in simpleSplit(s,'A',11,505):
        text(42,y,line,11,'A',grey);y-=16
    y-=10
def h(s):
    global y
    y-=7;text(42,y,s,14,'B');y-=23
def table(rows,widths):
    global y
    for i,row in enumerate(rows):
        box(42,y-15,510,26,navy if i==0 else bg if i%2 else '#fafcfc')
        x=51
        for s,w in zip(row,widths):
            assert pdfmetrics.stringWidth(s,'B' if i==0 else 'A',10)<w-10,s
            text(x,y-6,s,10,'B' if i==0 else 'A','white' if i==0 else navy);x+=w
        y-=26
    y-=17
def end():
    print(round(y));assert y>52
page(1,'01   /   Synthèse','Du fichier de ventes à la décision')
p("Le projet analyse deux années de ventes d’un distributeur britannique. Trois questions guident le travail. Quels mois concentrent les ventes ? Quels marchés dominent ? Les habitudes d’achat permettent-elles de distinguer des groupes de clients ?")
table([['Ventes brutes','Lignes de vente','Clients identifiés'],['20 533 741,91 £','1 019 654','5 878']],[180,160,170])
h('Le résultat à retenir')
p("Novembre 2011 est le premier mois en valeur avec 1 509 496,33 £. Novembre 2010 arrive juste derrière avec 1 470 272,48 £. Ces deux pics justifient de tester une préparation des stocks avant novembre. Deux années ne suffisent pas à établir une saisonnalité durable.")
p("Le Royaume-Uni représente environ 85 % des ventes brutes. Comparer les autres marchés séparément évite que cette concentration masque leurs évolutions.")
h('Ventes mensuelles en millions de livres')
vals=[float(r['gross_gbp']) for r in csv.DictReader(next(pathlib.Path('data/monthly').glob('part-*.csv')).open())]
for i,v in enumerate(vals):
    box(43+20.3*i,y-111,16,100*v/max(vals),teal if i in (11,23) else '#d68626' if i==24 else '#81adc0')
for i,label in [(0,'Déc. 09'),(6,'Juin 10'),(11,'Nov. 10'),(18,'Juin 11'),(22,'Nov. 11')]:
    text(43+20.3*i,y-128,label,9)
text(252,y-4,'1,47',9,'B',teal);text(503,y-4,'1,51',9,'B',teal)
y-=154
p("La barre orange ne couvre que les neuf premiers jours de décembre 2011. Les montants incluent les ventes positives, y compris celles sans identifiant client. Les avoirs sont comptabilisés à part. Ce total ne mesure ni le revenu net ni la marge.")
end()
page(2,'02   /   Architecture','Comment circulent les données')
p("Le calcul s’exécute sur un PC Windows. Docker Desktop fournit des conteneurs Linux pour Spark et PostgreSQL. La préparation Excel, les contrôles indépendants et Streamlit s’exécutent sur l’hôte.")
table([['Étape','Outil','Sortie et justification'],['1  Extraction','Python, Calamine','Un CSV avec la feuille source de chaque ligne'],['2  Traitement','PySpark, Spark SQL','Schéma explicite et contrôles des doublons'],['3  Stockage','Parquet','Lecture ciblée par mois et par colonne'],['4  Analyse','MLlib, SQL','Profils RFM et agrégats commerciaux'],['5  Publication','PostgreSQL 16','Quatre tables pour les requêtes du tableau de bord'],['6  Consultation','Streamlit, Plotly','Filtres et téléchargement CSV en local']],[108,135,267])
h('Une exécution distribuée sur une machine')
p("Le master répartit les ressources. Le driver soumet les tâches aux deux workers disposant chacun d’un cœur et de 1 400 Mio. Les six partitions initiales du CSV sont traitées par vagues. Les agrégations par clé redistribuent ensuite les données. Le stockage est un dossier partagé sur disque local.")
p("Configuration validée sur ce PC avec Spark 3.3.0, Java 11 et Python 3.9. L’image Confluent locale fournit Java et Python. La distribution Spark est montée en lecture seule. Aucun flux Kafka n’est utilisé. La configuration Apache 3.5.3 reste une variante non validée.")
h('Pourquoi séparer Parquet et PostgreSQL ?')
p("Parquet conserve le détail et les affectations RFM. PostgreSQL reçoit les tables monthly, regions, products et segments par COPY dans une transaction. Les contrôles précèdent le commit. Un échec annule le remplacement des tables. La base conserve ses données dans un volume Docker sans port public.")
end()
page(3,'03   /   Qualité','Éviter le double comptage')
p("Le fichier Online Retail II couvre le 1er décembre 2009 au 9 décembre 2011. Une ligne correspond à un article facturé. Plusieurs articles peuvent figurer sur une seule facture. Les identifiants restent du texte et les prix utilisent un type décimal.")
table([['Contrôle','Lignes','Décision'],['Deux feuilles Excel','1 067 371','525 461 et 541 910 lignes'],['Copies interfeuilles','22 523','Une copie retirée par correspondance'],['Après rapprochement','1 044 848','Base avant classement'],['Lignes exclues','6 029','Prix non positif ou donnée essentielle invalide'],['Avoirs et corrections','19 165','Quantité négative ou facture commençant par C'],['Ventes brutes','1 019 654','Quantité positive multipliée par le prix']],[142,91,277])
h('Une preuve avant de retirer des lignes')
p("Les deux feuilles se recouvrent du 1er au 9 décembre 2010 inclus. Après normalisation, intersectAll compare les huit colonnes métier et conserve les multiplicités. Les deux sélections et leur intersection contiennent chacune 22 523 lignes. Spark retient donc la seconde feuille sur cette période.")
p("La règle conserve les répétitions internes à chaque feuille. Sans identifiant de ligne fiable, il serait risqué de supprimer deux articles identiques d’une facture. Les prix nuls, les quantités nulles ou égales à zéro et les factures absentes sont exclus avant le classement des avoirs.")
h('Contrôle indépendant')
p("verify.py conserve au contraire la première feuille sur les jours communs. Il recalcule en Python les lignes, les factures distinctes et les montants avec Decimal. Les 75 comparaisons concordent sur les 25 mois. Les montants sont arrondis après agrégation au centime.")
end()
page(4,'04   /   Machine learning','Deux profils d’achat')
p("Au 10 décembre 2011, la récence mesure les jours depuis le dernier achat, la fréquence compte les factures distinctes et le montant additionne les ventes brutes par client. Les 5 878 clients identifiés couvrent 17 431 551,18 £, soit 84,9 % des ventes. Les lignes anonymes restent hors segmentation.")
h('Méthode et choix du modèle')
p("Chaque variable passe par ln(1 + x), puis est centrée et réduite. Cette transformation limite l’influence des montants extrêmes. VectorAssembler forme trois coordonnées par client. K-Means est exécuté via MLlib sur la JVM de Spark, avec la graine 42 et un maximum de 30 itérations.")
table([['Groupes testés','2','3','4'],['Silhouette','0,627','0,507','0,533']],[186,108,108,108])
p("La silhouette compare la cohésion interne et la séparation des groupes avec la distance euclidienne au carré. Le score le plus élevé parmi les trois essais conduit à retenir deux groupes. Ce score est calculé sur les clients utilisés pour l’ajustement.")
table([['Profil observé','Clients','Récence','Factures','Dépense moyenne'],['Achats récents','2 345','51 jours','12,61','6 509,47 £'],['Achats espacés','3 533','302 jours','2,09','613,32 £']],[131,68,82,89,140])
h('Interprétation commerciale')
p("Le premier groupe concentre 87,6 % des dépenses des clients identifiés. Une piste serait de tester une offre de fidélisation sur ce groupe et une relance sur le second avec des groupes témoins. Les moyennes décrivent des comportements passés et ne prédisent pas les départs.")
p("Avant usage opérationnel, comparer plusieurs graines et périodes, contrôler la stabilité des groupes et quantifier l’effet des retours. Les identifiants de groupe peuvent changer entre deux entraînements.")
end()
page(5,'05   /   Tableau de bord','Explorer les résultats')
p("La capture provient du tableau de bord local connecté à PostgreSQL. Les deux filtres modifient les indicateurs et les barres mensuelles. Le classement des produits conserve un périmètre mondial sur toute la période, explicitement indiqué à l’écran.")
c.drawImage('ventes.png',42,y-362,width=510,height=368);y-=387
h('Test de lecture')
p("En sélectionnant la France, on obtient 350 654,18 £, 622 factures cumulées par mois et 13 672 lignes. Les cartes affichent les livres arrondies. Le test compare ces valeurs à PostgreSQL puis contrôle le premier semestre 2011. L’export CSV reprend les mois sélectionnés.")
p("Le premier article par quantité est la référence 84077 avec 106 379 unités. Le classement retient les références commençant par un chiffre et disposant d’un libellé. Cette règle peut écarter certains produits. Les autres onglets décrivent les groupes RFM et la qualité de la source.")
end()
page(6,'06   /   Mesures et exploitation','Ce que mesure le benchmark')
p("Test identique sur les 25 mois du même dossier Parquet. Chaque moteur lit le type de ligne et le mois, filtre les ventes, compte les lignes par mois et trie le résultat. Les 25 comptes concordent. Chaque série comporte une première lecture suivie de trois essais sans cache applicatif explicite.")
table([['Moteur','1er passage','Essai 1','Essai 2','Essai 3','Médiane'],['Pandas 2.2.3','1,060 s','0,158 s','0,146 s','0,141 s','0,146 s'],['Spark 3.3.0','20,218 s','3,428 s','3,016 s','2,858 s','3,016 s']],[120,96,72,72,72,78])
h('Décision technique')
p("Pandas est plus rapide pour cette requête sur ce PC. Spark supporte le coût de planification, des échanges entre processus et du montage Docker. Pandas lit sur Windows via PyArrow. L’ordre des essais et le cache disque peuvent influencer les résultats. Ce test ne mesure ni l’ETL complet ni le passage à plusieurs machines.")
p("Spark reste pertinent ici pour travailler le partitionnement, les calculs distribués et MLlib. Les fenêtres de standardisation regroupent les 5 878 profils sur une seule partition. À plus grande échelle, calculer les statistiques séparément ou employer StandardScaler.")
h('Reproduire dans PowerShell')
p("Depuis le dossier retail-big-data, lancer ./pipeline.ps1 pour recalculer les sorties locales. Exécuter ensuite python -m streamlit run dashboard.py si le serveur est arrêté. Le fichier README.md détaille les dépendances et les commandes d’arrêt.")
for title,url in [('Tableau de bord local','http://127.0.0.1:18501'),('Spark Master local','http://127.0.0.1:18080'),('Source UCI · Daqing Chen (2019) · Online Retail II · CC BY 4.0','https://doi.org/10.24432/C5CG6D')]:
    text(42,y,title,11,'B',teal);c.linkURL(url,(42,y-3,510,y+12));y-=23
p("Les résultats correspondent à une exécution locale du 19 décembre 2026. Les données détaillées sont stockées localement. Aucune donnée client individuelle ne figure dans le rapport.")
end()
c.save()
