# Retail Big Data Analytics · Hamza Kiry

[Démo interactive](https://hamza-kiry-portfolio.vercel.app/retail/index.html?fr) · [Étude de cas](https://hamza-kiry-portfolio.vercel.app/#/projects/retail-big-data-analytics) · [Rapport PDF](Retail_Analytics_Hamza_Kiry.pdf)

Comment éviter de compter deux fois les ventes lorsque deux feuilles Excel se chevauchent ? Ce projet rapproche **1 067 371 lignes**, en écarte 22 523 présentes dans les deux feuilles, puis analyse les ventes de 43 marchés. Deux workers Spark exécutent les transformations sur une machine avec Docker Compose.

![Ventes mensuelles et articles les plus vendus](ventes.png)

## Résultats de l’exécution de référence

- **20 533 741,91 £** de ventes brutes avant avoirs et corrections.
- **5 878 clients identifiés** regroupés par récence, fréquence et dépenses. K-Means à deux groupes obtient une silhouette de 0,627 parmi trois configurations testées.
- **75 indicateurs contrôlés** en Python indépendamment du calcul Spark.
- La médiane du comptage mensuel après chauffe atteint 0,146 s avec Pandas et 3,016 s avec Spark sur ce poste. Détails et limites dans le rapport.

La démo web charge uniquement les agrégats de demo/results.json. L’application complète Streamlit interroge PostgreSQL et propose un export CSV. Pour essayer la démo seule, lancer python -m http.server 8000 --bind 127.0.0.1 --directory demo puis ouvrir http://127.0.0.1:8000/. Pour régénérer les données de démonstration après le pipeline, lancer python export_demo.py.

<details><summary>Voir les groupes clients et le contrôle des données</summary>

![Segmentation](segments.png)

![Qualité](qualite.png)

</details>

## Lancement sur le poste de développement

Les résultats de référence proviennent du poste de développement. Le script complet régénère les données et remplace les quatre tables dédiées du projet. Dans PowerShell, ouvrir le répertoire du projet.

```powershell
./pipeline.ps1
python -m streamlit run dashboard.py
```

Si les données existent et que le PC redémarre, il suffit de lancer Docker Desktop puis les deux commandes suivantes. Le cluster Spark est inutile pour la simple consultation.

```powershell
docker compose -f warehouse.yaml up -d --wait
python -m streamlit run dashboard.py
```

Sur un nouveau poste Windows, installer les dépendances dans un environnement Python 3.13 avec python -m pip install -r requirements.txt. Vérifier le chemin SPARK_DIST dans env-pc.ps1. Le dossier doit contenir bin, jars et python/lib de Spark 3.3.0. Il est possible de récupérer cette distribution séparément avec python -m pip install --no-deps --target .spark-dist pyspark==3.3.0 puis de définir SPARK_DIST sur le chemin absolu du sous-dossier pyspark. Le Python de Windows ne charge pas PySpark. Utiliser Docker Desktop Linux avec accès à ce dossier et environ 8 Go de mémoire. Le fichier compose.local.yaml réutilise l’image confluentinc/cp-kafka:7.3.0 comme environnement Java et Python, uniquement en laboratoire local. Le script pipeline.ps1 sélectionne cette variante. Les services ne doivent pas être exposés sur Internet.

## Chaîne de traitement

| Fichier | Rôle |
|---|---|
| prepare.py | Contrôle de l’archive UCI, conversion des deux feuilles en CSV |
| run.ps1 et jobs/audit.py | Lancement Spark, contrôle interfeuilles, Parquet mensuel, ventes mensuelles |
| verify.py | Vérification indépendante des 75 indicateurs |
| analytics.ps1 et jobs/analytics.py | Mesures Spark, marchés, articles et K-Means via MLlib sur la JVM |
| warehouse.py | Mesure Pandas, comparaison et chargement atomique des quatre tables par COPY |
| warehouse.yaml | Base PostgreSQL 16, volume persistant et secret local .db-pass généré au premier chargement |
| check_dashboard.py | Vérification des profils, des filtres et des indicateurs avec PostgreSQL |
| dashboard.py | Requêtes psql par docker compose exec et cache de 300 secondes. Les scores et contrôles proviennent des fichiers JSON |
| report.py | Mise en page du rapport historique avec les polices Arial de Windows. Les valeurs du rapport sont figées |
 
## Résultats et limites

Le dossier data/curated est partitionné par mois. data/rfm contient les profils et identifiants à garder en local. Les synthèses mensuelles, par marché, par produit et par segment sont dans data/monthly, regions, products et segments. Le montant brut est calculé sur les lignes positives retenues. Les retours ne sont pas soustraits. Les segments sont des groupes descriptifs sur l’ensemble de l’historique.
 
L’archive de partage inclut un dossier resultats avec les synthèses et contrôles du 19 décembre 2026. Elle exclut les fichiers sources, les identifiants, le mot de passe et les images Docker. Une reproduction requiert le téléchargement de la source et des dépendances. Les tables sont régénérées à chaque passage. Ne pas perdre .db-pass si le volume existe. Pour arrêter PostgreSQL sans effacer le volume, utiliser docker compose -f warehouse.yaml down. Pour Streamlit dans un terminal, utiliser Ctrl+C.

## Détail du premier traitement

**Question de départ** — Combien le commerçant a-t-il facturé en ventes positives par mois, sans compter deux fois les lignes recopiées entre deux feuilles Excel ?

Source : [Online Retail II, Daqing Chen, UCI, 2019](https://doi.org/10.24432/C5CG6D), licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Données du 1er décembre 2009 au 9 décembre 2011. Les transformations ci-dessous produisent une copie de travail locale. Garder les fichiers individuels dans le dossier data ignoré par Git.

## 1. Ouvrir PowerShell dans ce dossier

```powershell
# Ouvrir PowerShell à la racine du dépôt
docker info --format '{{.ServerVersion}}'
python --version
```

Docker Desktop doit être lancé en mode Linux. La première commande Docker demande au moteur sa version. Si elle échoue, ouvrir Docker Desktop avant la suite.

## 2. Extraire les données

```powershell
python -m pip install --target .deps python-calamine==0.11.0
$env:PYTHONPATH = ".deps"
python prepare.py
Get-Content data/lines.csv -First 3
```

La dépendance est déjà installée sur ce PC dans .deps. Le script télécharge le ZIP UCI si nécessaire, vérifie son empreinte, ouvre les deux feuilles et produit un CSV UTF-8. La colonne sheet permet de retrouver la feuille d’origine. Les identifiants restent du texte car certaines factures commencent par C.

**À calculer soi-même.** Sur la première ligne, 12 articles à 6,95 £ donnent 83,40 £. La deuxième ligne porte le même numéro de facture mais un autre code produit. Supprimer les doublons par numéro de facture ferait donc disparaître une vraie vente.

| Feuille | Lignes | Première date | Dernière date |
|---|---:|---|---|
| 1 | 525 461 | 01/12/2009 | 09/12/2010 |
| 2 | 541 910 | 01/12/2010 | 09/12/2011 |

## 3. Comprendre le cluster

```powershell
. ./env-pc.ps1
docker compose config --images
docker compose up -d --scale worker=2
docker compose ps
(Invoke-RestMethod http://127.0.0.1:18080/json/).workers | Format-Table state,cores,memory
```

Le point suivi d’une espace charge les variables dans le terminal courant. Refaire cette étape dans chaque nouveau terminal sur ce PC. Le fichier compose.yaml décrit le cluster. compose.local.yaml réutilise Java 11 et Python 3.9 de l’image locale Confluent et monte les fichiers Spark 3.3.0 de Windows en lecture seule. Aucun service Kafka ne tourne. Cette configuration pédagogique contourne une incompatibilité de Python 3.13 avec PySpark 3.3. La configuration Apache standard est séparée et se lance sans ces deux variables dans un nouveau terminal une fois son image téléchargée.

- Le **master** attribue les ressources. [Ouvrir son interface](http://127.0.0.1:18080).
- Le **driver** exécute le programme Python et organise les tâches.
- Les deux **workers** hébergent les exécuteurs qui traitent les données, un cœur chacun.
- Le dossier data est partagé. Chaque conteneur le voit sous /data. Il s’agit de plusieurs processus sur un seul PC.

## 4. Exécuter et observer

```powershell
./run.ps1
```

Le script démarre aussi les services si nécessaire. Il lance spark-submit en mode cluster autonome avec le driver dans son conteneur. Pendant le calcul, ouvrir [Spark UI](http://127.0.0.1:14040), puis Jobs, Stages et Executors. La page 14040 se ferme à la fin du calcul. La page 18080 reste accessible.

Lire [jobs/audit.py](jobs/audit.py) dans l’ordre. Le schéma impose un type décimal pour les prix. Le CSV est lu par morceaux d’environ 16 Mio, soit six partitions ici. Une transformation comme filter prépare un calcul. Une action comme count le déclenche. Le cache évite de relire la même source plusieurs fois.

**Piège des neuf jours.** Les deux feuilles contiennent chacune 22 523 lignes du 1er au 9 décembre 2010. intersectAll compare toutes les colonnes sauf sheet en respectant les répétitions. Le programme exige que l’intersection ait la taille de chacune des deux sélections avant de ne conserver que la seconde sur cette période.

1 067 371 − 22 523 = **1 044 848 lignes conservées**. Ce nombre inclut les avoirs et les lignes mises à l’écart.

- excluded regroupe les prix absents ou non positifs, quantités nulles ou manquantes et factures absentes.
- credit regroupe ensuite quantités négatives ou factures commençant par C. Ce regroupement inclut des corrections possibles.
- sale contient les autres lignes. Le montant brut est la quantité multipliée par le prix. Un client non identifié reste inclus. Ce montant ne déduit pas les avoirs.

Le résultat détaillé est écrit en Parquet par mois. Spark SQL relit ces fichiers, regroupe par mois et calcule le nombre de lignes, de factures distinctes et le montant brut. Seul le petit résultat final est rassemblé en un fichier CSV. Une réexécution remplace les dossiers générés curated et monthly.

## 5. Vérifier sans faire confiance au premier résultat

```powershell
Get-Content data/audit.json
Get-ChildItem data/curated -Directory
Get-Content data/monthly/part-*.csv
python verify.py
```

verify.py recalcule les trois indicateurs avec le module Decimal de Python et conserve la première feuille sur la période commune. Il confronte 25 mois × 3 valeurs aux sorties Spark. Décembre 2011 s’arrête le 9, donc éviter une comparaison directe avec un mois complet.

**Exercice.** Trouver le mois complet au montant brut le plus élevé. Expliquer pourquoi le nombre de factures est inférieur au nombre de lignes.

```powershell
Import-Csv (Get-ChildItem data/monthly/part-*.csv).FullName |
  Where-Object month -ne '2011-12' |
  Sort-Object { [decimal]$_.gross_gbp } -Descending |
  Select-Object -First 3
```

## 6. Arrêter le cluster après le TP

```powershell
. ./env-pc.ps1
docker compose down
```

Les fichiers data restent sur le disque. Pour reprendre, relancer les étapes 3 et 4. Ce volume tient en mémoire sur ce PC. L’intérêt du TP est d’apprendre à distribuer et contrôler un calcul. La comparaison mesurée figure en page 6 du rapport.
