# sentiment-app : dépôt du binôme

Application fil rouge du cours **Développement et déploiement d'applications intelligentes**.

Ce dépôt grandit chaque semaine ; la semaine 1 met en place le cadrage et l'environnement.

**Note pour l'évaluation :** les commits attribués à `manalnaaimedu-byte` et à
`manalnaaim` correspondent au même membre du binôme, Naaim Manal. [Détails et
exemples de commits](#attribution-des-commits-de-naaim-manal).

## Installation (3 commandes)

```bash
python -m venv .venv
source .venv/bin/activate        # Windows PowerShell : .venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Vérifier son installation

```bash
python scripts/check_setup.py    # Diagnostic lisible : versions, dossiers, Git
pytest -q                        # Mêmes vérifications sous forme de tests
```

La démarche complète de test, étape par étape, est dans `TESTS.md`.

## Lancer avec Docker Compose (complément au TP6)

Le modèle reste hors des images et est monté en lecture seule depuis `models/`.
Le dépôt utilise `models/sentiment.joblib`; le conteneur le reçoit via `MODEL_PATH`.
`SENTIMENT_MODELE` reste accepté pour les usages historiques hors Docker.
Le RAG est désactivé par défaut (`RAG_ENABLED=false`) afin que l'API sentiment
et la roue fonctionnent sans dépendances ni modèle d'embedding. Pour TP7,
installez `requirements-rag.txt` et activez `RAG_ENABLED=true` dans `.env`
après avoir installé le modèle localement. Dans Compose, son cache Hugging Face
est monté en lecture seule. Les documents de cours ne sont pas versionnés :
placez dans `data/corpus/` uniquement les copies que vous êtes autorisé à
utiliser. Le jeu d'évaluation fourni avec le cours reste local également.
Par défaut, seuls `Chapitre4_support.md` et `TP7_prerequis.md` sont
approuvés comme sources. Après revue de provenance et de contenu, ajoutez
explicitement tout nouveau nom de fichier à
`RAG_SOURCES_APPROUVEES` dans `.env`; l'ingestion refuse les fichiers non
approuvés et la recherche les exclut même s'ils sont déjà présents dans l'index.
Les images API et interface installent respectivement `requirements-api.txt` et
`requirements-ui.txt`, afin de ne pas embarquer les dépendances des autres TP.

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env } # conserver un .env existant
docker compose config --quiet
docker compose up -d --build --wait
```

L'API est disponible sur `http://localhost:8000` et l'interface sur
`http://localhost:8501`. Pour démarrer MLflow en option :
`docker compose --profile tracking up -d mlflow`. Arrêt : `docker compose down`.

## Structure

```text
sentiment-app/
├── README.md                 # Ce fichier
├── requirements.txt          # Dépendances de tout le semestre
├── requirements-dev.txt      # Outils de qualité (ruff, mypy, pre-commit)
├── pyproject.toml            # Configuration de ruff, mypy et coverage
├── pytest.ini                # Configuration de pytest
├── .gitignore                # Fichiers exclus de Git
├── .dockerignore             # Fichiers exclus du contexte Docker
├── .pre-commit-config.yaml   # Crochet de pré-commit
├── CHANGELOG.md              # Journal des versions (TP6)
├── Dockerfile                # Image API en deux étapes
├── docker-compose.yml        # API, interface et profil MLflow
├── requirements-api.txt      # Dépendances d'exécution de l'API
├── requirements-ui.txt       # Dépendances d'exécution de l'interface
├── requirements-rag.txt      # Dépendances optionnelles du TP7
├── etapes/                   # Dockerfiles intermédiaires v1 et v2
│
├── sentiment_app/            # Paquet installable (TP6)
│   ├── __init__.py           # Version 0.6.0
│   ├── __main__.py           # Point d'entrée
│   ├── cli.py                # Commande sentiment
│   └── predict.py            # Fonction predict()
│
├── api/                      # API FastAPI (TP3)
│   ├── __init__.py
│   ├── main.py               # Routes /, /health, /predict
│   ├── model.py              # Enveloppe du modèle (seuil d'abstention)
│   └── schemas.py            # Contrat Pydantic (validation)
│
├── ui/                       # Interface Streamlit (TP5)
│   ├── __init__.py
│   ├── Dockerfile            # Image Streamlit
│   ├── app.py                # Page web (un avis / fichier d'avis)
│   ├── client.py             # Client HTTP qui appelle l'API
│   └── rag_app.py            # Interface RAG (TP7)
│
├── llm/                      # Client du modèle local (TP7)
├── rag/                      # Ingestion, recherche et génération (TP7)
│
├── src/                      # Modèle et scripts (TP2)
│   ├── make_demo.py          # Génère le jeu de démonstration
│   ├── train.py              # Entraîne le modèle (TF-IDF + logreg)
│   ├── evaluate.py           # Évalue et affiche les erreurs
│   ├── predict.py             # Fonction predict() utilisée par l'API
│   ├── courbe_seuil.py       # Mesure le seuil d'abstention
│   └── bilan_jeu_or.py       # Bilan des 20 avis du jeu d'or
│
├── tests/                    # Tests pytest (TP1 à TP7)
│   ├── test_environment.py   # Tests d'environnement (TP1)
│   ├── test_cadrage.py       # Tests des fiches de cadrage (TP1)
│   ├── test_git_history.py   # Tests de l'historique Git (TP1)
│   ├── test_model.py         # Tests du modèle (TP2)
│   ├── test_api.py           # Tests de l'API (TP3)
│   ├── test_limites.py       # Tests aux limites (TP4)
│   ├── test_integration.py   # Tests d'intégration (TP4)
│   ├── test_jeu_or.py        # Tests du jeu d'or (TP4)
│   ├── test_client.py        # Tests du client HTTP (TP5)
│   ├── test_interface.py     # Tests de la page Streamlit (TP5)
│   ├── test_packaging.py     # Tests du paquet (TP6)
│   ├── test_tp6_conformite.py # Tests Docker/Compose complémentaires
│   └── test_rag.py           # Tests du RAG (TP7)
│
├── data/                     # Jeux de données
│   ├── .gitkeep
│   ├── sample_reviews.csv    # Exemple fourni au TP1
│   ├── demo_reviews.csv      # Généré par make_demo.py (hors Git)
│   ├── jeu_or.csv            # Les 20 avis du jeu d'or (TP4)
│   └── avis_exemple.csv      # Exemple pour l'interface (TP5)
│
├── models/                   # Modèles entraînés
│   ├── .gitkeep
│   ├── metrics.json          # Mesures du modèle (versionné)
│   └── sentiment.joblib      # Modèle (jamais dans Git)
│
├── scripts/                  # Utilitaires
│   ├── check_setup.py        # Diagnostic de l'environnement
│   ├── new_cadrage.py        # Crée une nouvelle fiche de cadrage
│   ├── smoke_test.py         # Test de réception Docker/Compose (complément TP8)
│   ├── setup.ps1             # Installation sous Windows
│   └── setup.sh              # Installation sous Linux/macOS
│
└── docs/                     # Documentation et comptes rendus
    ├── cadrage/              # Fiches de cadrage (TP1)
    │   ├── TEMPLATE.md
    │   ├── EXEMPLE-corrige.md
    │   ├── BANQUE-DE-CAS.md
    │   ├── cas1-pharmacie.md
    │   ├── cas2-reglement.md
    │   └── cas3-avis-negatifs.md
    ├── semaine2.md            # Compte rendu TP2
    ├── semaine3.md            # Compte rendu TP3
    ├── semaine4.md            # Compte rendu TP4
    ├── semaine5.md            # Compte rendu TP5
    ├── semaine6.md           # Compte rendu TP6 packaging
    ├── RAPPORT_DOCKER_COMPOSE.md # Compte rendu complémentaire Docker/Compose
    └── RAPPORT_TP7.md        # Compte rendu RAG
```

## Membres du binôme

| Rôle | Nom | Identifiant GitHub | Travail de la semaine 1 |
|---|---|---|---|
| Membre A | Naaim Manal | [@manalnaaim](https://github.com/manalnaaim) | Cadrage cas 3 + tests + check_setup + vérification CI |
| Membre B | Abdelali Rania | [@Rania20042004](https://github.com/Rania20042004) | Cadrage cas 1 et 2 + dépôt GitHub + setup |

### Attribution des commits de Naaim Manal

Naaim Manal utilise les deux comptes GitHub
[@manalnaaim](https://github.com/manalnaaim) et
[@manalnaaimedu-byte](https://github.com/manalnaaimedu-byte). Les commits plus
anciens de ce dépôt, par exemple [le commit du 4 décembre 2026](https://github.com/manalnaaim/TP1_TP6_rania_manal/commit/8e6b8e8c556e0e207c3189087ccb8d11fed8644f),
peuvent apparaître sous `manalnaaimedu-byte` ; les commits récents, dont
[celui du 29 décembre 2026](https://github.com/manalnaaim/TP1_TP6_rania_manal/commit/a5e7b7c87c69449ecf9d1e8fb3bfe8cb4c26758c),
apparaissent sous `manalnaaim`. Ces deux identifiants correspondent au même
membre du binôme et ne représentent pas deux personnes différentes.

## Répartition du travail (TP1 à TP7)

| Semaine | Membre A (Manal) | Membre B (Rania) |
|---|---|---|
| **TP1** | Cadrage cas 3, création du dépôt, script `check_setup`, vérification CI. | Rédaction des fiches cas 1 et 2, setup de l'environnement. |
| **TP2** | Installation du kit, entraînement du modèle (démo et Allociné), `docs/semaine2.md`. | Relecture des erreurs, vérification des métriques. |
| **TP3** | Création de l'API (`api/main.py`), correction des schémas, tests `/docs`. | Rédaction de `docs/semaine3.md`, vérification des refus (422). |
| **TP4** | Tests d'intégration (`test_integration.py`), correction des pannes (500), jeu d'or. | Tests du client, vérification des erreurs (xfail). |
| **TP5** | Création de l'interface Streamlit (`ui/app.py`), connexion avec l'API. | Rédaction de `docs/semaine5.md`, tests des erreurs (API injoignable). |
| **TP6** | Création du paquet (`sentiment_app/`), configuration de la roue. | Rédaction de `docs/semaine6.md`, tests du paquet. | 
| **TP7** | Client LLM, validation JSON, embeddings et évaluation. | Ingestion, recherche, génération, API et essais d'injection. |
