# Compte rendu complémentaire — Docker et Docker Compose

Le TP6 officiel du dépôt porte sur le packaging Python (`sentiment_app` et la
roue). Ce document conserve les mesures du travail Docker/Compose réalisé en
complément; l'énoncé du TP4 situe ce sujet à la semaine 8.

- **Binôme :** Naaim Manal et Abdelali Rania (noms des auteurs présents dans l'historique Git)
- **Dépôt :** `sentiment-app`
**Date des mesures :** 4 décembre 2026 (contrôles locaux; v1 testé en contexte isolé)

**Revalidation complémentaire :** le 28 décembre 2026, après l'ajout du
démarrage conditionnel du RAG, les images Compose ont été reconstruites avec
`RAG_ENABLED=false`. L'API sentiment et l'interface ont été saines et le test
de réception a de nouveau réussi **9/9**. Les trois routes RAG ont répondu
HTTP 503 comme prévu lorsque le RAG est désactivé.

**Revalidation finale :** le 29 décembre 2026, après les derniers changements,
Compose a été rebâti et le test de réception a réussi **9/9** sur les ports
18080 (API) et 18501 (UI). Le test a été rejoué après la correction du décodage
UTF-8 de la sortie Docker sous Windows : **9/9**, code de sortie 0. Le stack
déjà actif a été conservé.

Les tests Python ont aussi été rejoués après la correction de l'initialisation
de l'interface TP5 et du filtrage des sources RAG : **164 passed, 3 xfailed**;
couverture de `api/` : **100 %**.
Les cinq tests Streamlit passent avec le RAG désactivé dans leur API de test.
La roue a été installée hors du dépôt et l'API y a démarré sans dépendances
RAG : `/health` a répondu 200 et les routes RAG désactivées ont répondu 503.

## Résultats

Le dépôt utilise `models/sentiment.joblib`. L'API charge le modèle via
`sentiment_app.predict`; `MODEL_PATH` est prioritaire et `SENTIMENT_MODELE`
reste compatible avec les usages précédents. Le modèle est monté en lecture
seule dans le conteneur et n'est pas copié dans les images.

| Mesure | Résultat observé |
|---|---|
| Contexte v1 réel sans `.dockerignore` | Non transféré : il inclurait le vrai `.env` et le `.venv` local (1,95 Go) |
| Reproduction v1 assainie sans `.dockerignore` | Projet de travail expurgé du vrai `.env`, du `.venv` et de `.git`, avec remplacements factices; payload de 599 791 octets |
| Contexte avec `.dockerignore` | 35,24 kB pour l'API et 10,76 kB pour l'UI (BuildKit) |
| Reproduction v1 assainie : build / rebuild après changement de `api/` | 22,00 s / 133,17 s; le premier build réutilisait les couches en cache, tandis que le rebuild relance `pip install` |
| Image v1 assainie / endpoint | 761 159 271 octets; `.env` factice et marqueur `.venv` présents dans l'image; `/health` répond 200 |
| T4 v1 filtrée par `.dockerignore` | Copie temporaire sans vrais fichiers locaux; payload local de 600 532 octets et transfert BuildKit de 12,05 kB; marqueurs `.env` et `.venv` factices ignorés |
| T4 v1 : build à froid (`--no-cache`) / rebuild après changement d'API | 93,45 s / 129,42 s; `RUN pip install` s'exécute dans les deux cas, conformément à l'ordre v1 |
| Image v1 filtrée par `.dockerignore` | 760 505 801 octets; les marqueurs `.env` et `.venv` sont absents |
| Build v2 initial / rebuild après changement de `api/` | 39,83 s / 4,86 s; au rebuild, `pip install` reste `CACHED` |
| Rebuild v2 après changement de `requirements-api.txt` | 43,92 s; `pip install` est réexécuté et le fichier est ensuite restauré à l'identique |
| Taille v2 / v3 | 589,7 MB / 607,1 MB |
| Rebuild v3 après changement de `api/` | 2,00 s; les dépendances restent `CACHED` |
| Images Compose API / UI | 607 MB / 797 MB |
| Profil MLflow (`tracking`) | HTTP 200 sur le port 5000; image de 1 247 888 484 octets; le volume nommé persiste après `down` |
| Test de réception `scripts/smoke_test.py` | 9/9 réussi sur les ports 18080 (API) et 18501 (UI) |
| `tests/test_api.py tests/test_tp6_conformite.py` | 32 passed |
| Suite complète `pytest -q` | 134 passed, 3 xfailed |
| Couverture `pytest --cov=api --cov-fail-under=95` | 100 %, seuil de 95 % atteint |
| `ruff check .` / `mypy api` | Tous les contrôles passent |
| Tests de cadrage / environnement / historique | 13 / 23 / 3 passed |
| Diagnostic `scripts/check_setup.py` | 0 erreur, 1 avertissement (Python 3.12 au lieu de 3.11) |

### Sortie complète du test de réception (T12)

Relancé le 4 décembre 2026 avec les ports 18080 (API) et 18501 (UI) :

```text
OK 1/9 : Compose a démarré API et interface
OK 2/9 : GET /health répond
OK 3/9 : le modèle est chargé
OK 4/9 : avis positif
OK 5/9 : avis négatif
OK 6/9 : un texte vide est refusé (422)
OK 7/9 : l'interface Streamlit répond
OK 8/9 : l'API ne tourne pas en root
OK 9/9 : .env n'est pas présent dans le conteneur
Résultat : 9/9 vérifications réussies
```

Le kit `appliquer_tp6.py` a été exécuté avec `--check`, puis appliqué sans
forcer le remplacement de fichiers déjà présents. Le contrôle a validé Python,
les fichiers applicatifs, le modèle et `.gitignore`. Docker CLI 29.8.2 et
Compose v5.5.1 sont installés. Après redémarrage de WSL et lancement de Docker
Desktop, `docker info --format "{{.OSType}}"` renvoie `linux` et
`docker compose config --quiet` est valide.

Le premier démarrage de Compose a échoué parce que le port 8000 était déjà
utilisé par le conteneur préexistant `airbyte-abctl-control-plane`. Ce
conteneur n'a pas été arrêté ni modifié; la pile Sentiment a été testée sur
des ports libres et a réussi 9/9 contrôles.

Au lancement initial de Docker Desktop, le tableau de bord affichait **Docker
Engine stopped unexpectedly** avec l'erreur WSL `0xc00000fd`. Après
`wsl --shutdown`, WSL a indiqué que sa version était déjà à jour et Docker
Desktop a démarré le moteur Linux. Pour ne pas transmettre le `.env` réel ni
le `.venv` local (1,95 Go), le build v1 du dépôt complet n'a pas été lancé.
Une reproduction assainie sans `.dockerignore` a utilisé le projet de travail,
en excluant notamment `.env`, `.venv`, `.git` et les sorties Java, puis en
ajoutant un `.env` factice et un marqueur `.venv`. L'image contenait bien ces
deux fichiers factices et l'API répondait 200 sur `/health`. Le payload local
était de 599 791 octets. Le premier build a pris 22,00 s avec les couches déjà
en cache; après modification de `api/main.py`, le rebuild a pris 133,17 s et
a relancé `pip install`. Ces mesures décrivent ce contexte assaini, pas le
contexte réel incluant le vrai `.env` et le `.venv`.
Pour compléter T4 sans réutiliser ces fichiers locaux, une seconde copie
temporaire conservait le vrai `.dockerignore`, mais excluait `.env`, `.venv`,
`.git` et les sorties Java; elle contenait uniquement des marqueurs factices.
Le build v1 `--no-cache` a pris 93,45 s, transféré 12,05 kB selon BuildKit et
produit une image de 760 505 801 octets. Les marqueurs factices étaient absents
de l'image. Après une modification temporaire de `api/main.py`, le rebuild a
pris 129,42 s et a réexécuté `pip install`. Ces mesures de T4 sont celles d'un
contexte filtré reproductible; elles ne prétendent pas mesurer le transfert du
vrai `.venv` local.
Le profil MLflow a été testé sur le port 5000; après `docker compose down`, le
conteneur et le réseau ont été retirés, tandis que le volume nommé a persisté
comme attendu.

## Réponses aux questions

### Q1 — Cache Docker

En v1, `COPY . .` précède `RUN pip install`. Une modification de `api/main.py`
change donc la couche produite par `COPY`; Docker invalide toutes les couches
suivantes et relance l'installation. En v2, `requirements-api.txt` est copié
et installé avant le code. Une modification dans `api/` ne change pas cette
couche, donc les dépendances restent en cache. En revanche, modifier
`requirements-api.txt` invalide sa couche et relance `pip install`.

La reproduction v1 assainie confirme le mécanisme : son build initial a pris
22,00 s avec les couches déjà en cache; après une modification d'`api/`,
`pip install` a été relancé et le rebuild a pris 133,17 s. La mesure v2
confirme l'amélioration : après une modification de `api/`, le rebuild a pris
4,86 s et `pip install` est resté `CACHED`. Un changement temporaire dans
`requirements-api.txt` a déclenché `pip install` et un rebuild de 43,92 s; le
fichier a été restauré à l'identique. Le build v1 avec le vrai contexte du
dépôt n'a pas été exécuté; ces mesures ne décrivent que le contexte assaini et
n'incluent pas le `.env` ni le `.venv` local.
La mesure T4, après activation de `.dockerignore`, a également un build à
froid `--no-cache` de 93,45 s; modifier `api/` a relancé `pip install` et le
rebuild a pris 129,42 s. Les marqueurs factices `.env` et `.venv` ont été
exclus de l'image filtrée.

### Q2 — Réseau

**(a)** `127.0.0.1` n'est accessible que depuis le conteneur lui-même. Uvicorn
doit écouter sur `0.0.0.0` pour accepter les connexions provenant de
l'interface réseau du conteneur et du port publié par Docker.

**(b)** Dans Compose, `api` est le nom DNS du service sur le réseau `backend`.
L'interface doit utiliser `http://api:8000`. `localhost` désignerait le
conteneur UI lui-même, pas le conteneur API.

### Q3 — Construction en deux étapes

La v3 mesurée fait 607,1 MB, contre 589,7 MB pour la v2 : elle est donc
environ 17,4 MB plus grande. Dans cette configuration, le builder installe les
dépendances Python puis l'image runtime reçoit le virtualenv complet. Comme
les dépendances nécessaires à l'exécution sont elles aussi présentes dans ce
virtualenv, le multi-stage n'est pas garanti plus petit que v2. Il réduit
surtout la taille lorsque l'étape de build utilise des compilateurs, en-têtes
ou autres outils qui ne sont pas nécessaires à l'exécution et qui ne sont pas copiés dans l'image
finale.

L'essentiel de la taille vient de Python et de ses dépendances numériques
(`scikit-learn`, NumPy et SciPy), qui doivent aussi rester dans l'image runtime.

### Q4 — Modèle monté en volume

**Avantages :** le modèle peut être remplacé ou mis à jour sans reconstruire
l'image; il n'est pas inclus dans le contexte ni distribué dans l'image, ce qui
évite d'alourdir celle-ci et permet de garder l'artefact séparé du code.

**Inconvénients :** le fichier doit être présent au bon emplacement sur chaque
hôte; le déploiement dépend de la configuration du volume, des permissions et
de la compatibilité entre le modèle et la version de scikit-learn.

J'embarquerais plutôt le modèle dans l'image lorsque code et modèle doivent
être livrés comme un artefact immuable et reproductible, par exemple pour un
déploiement sans stockage partagé ou sans accès réseau au modèle.

### Q5 — Hygiène et secrets

Sans `.dockerignore`, le contexte pourrait inclure `.env` et ses secrets, ainsi
que `.venv`, les caches, les données, les tests et les fichiers du dépôt. Cela
augmente le contexte et peut exposer des secrets dans l'image ou ses couches.
Le build du contexte réel sans filtre n'a pas été exécuté pour éviter d'y
copier la configuration locale. La reproduction T3 assainie sans
`.dockerignore`, avec un `.env` factice, a confirmé que `COPY . .` copie ces
fichiers dans l'image. Le test de réception confirme que `.env` est absent du
conteneur final filtré.

Une clé destinée à un service externe doit être fournie à l'exécution, de
préférence comme secret Docker/Compose ou secret de l'orchestrateur monté dans
le conteneur. Elle ne doit apparaître ni dans le Dockerfile, ni dans l'image,
ni dans Git.

## Difficultés rencontrées

1. Docker Desktop s'arrêtait avec l'erreur WSL `0xc00000fd`. Après arrêt de
   WSL et relancement de Docker Desktop, le moteur a répondu `linux`.
2. Le port 8000 était occupé par un conteneur Airbyte existant; les contrôles
   Compose ont donc utilisé les ports 18080 et 18501 sans toucher à ce service.
3. Le dépôt possède déjà `sentiment_app.predict` et le modèle
   `models/sentiment.joblib`; l'intégration conserve cette architecture et
   prend en charge `MODEL_PATH` sans supprimer la compatibilité
   `SENTIMENT_MODELE`.

## Répartition du travail

- **Naaim Manal :** préparation du projet et configuration de `MODEL_PATH`
  (T1–T2), création des Dockerfiles v1 et v2, mise en place du
  `.dockerignore`, mesures du contexte et du cache, lancement manuel du
  conteneur et construction multi-étapes (T3–T7).
- **Abdelali Rania :** configuration de Docker Compose pour l'API, l'interface
  et MLflow, externalisation des paramètres, exécution du test de réception
  et des tests de conformité (T8–T12).
- **Ensemble :** vérification des résultats, réponses aux questions,
  documentation des difficultés, versionnement et validation finale (T13–T14).
