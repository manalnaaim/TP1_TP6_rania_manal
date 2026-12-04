# Rapport TP6 — Docker et Docker Compose

- **Binôme :** Naaim Manal et Abdelali Rania (noms des auteurs présents dans l'historique Git)
- **Dépôt :** `sentiment-app`
**Date des mesures :** 4 décembre 2026 (contrôles locaux; v1 testé en contexte isolé)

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
| Build v2 initial / rebuild après changement de `api/` | 39,83 s / 4,86 s; au rebuild, `pip install` reste `CACHED` |
| Rebuild v2 après changement de `requirements-api.txt` | 43,92 s; `pip install` est réexécuté et le fichier est ensuite restauré à l'identique |
| Taille v2 / v3 | 589,7 MB / 607,1 MB |
| Rebuild v3 après changement de `api/` | 2,00 s; les dépendances restent `CACHED` |
| Images Compose API / UI | 607 MB / 797 MB |
| Profil MLflow (`tracking`) | HTTP 200 sur le port 5000; image de 1 247 888 484 octets; le volume nommé persiste après `down` |
| Test de réception `scripts/smoke_test.py` | 9/9 réussi sur les ports 18080 (API) et 18501 (UI) |
| `tests/test_api.py tests/test_tp6_conformite.py` | 32 passed |
| Suite complète `pytest -q` | 134 passed, 6 skipped, 3 xfailed |
| Couverture `pytest --cov=api --cov-fail-under=95` | 100 %, seuil de 95 % atteint |
| `ruff check .` / `mypy api` | Tous les contrôles passent |
| Tests de cadrage / environnement / historique | 13 / 23 / 3 passed |
| Diagnostic `scripts/check_setup.py` | 0 erreur, 1 avertissement (Python 3.12 au lieu de 3.11) |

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
Le build sans filtre n'a pas été exécuté pour éviter d'y copier la configuration
locale. Le test de réception confirme que `.env` est absent du conteneur final.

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
