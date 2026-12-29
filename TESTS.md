# Démarche à suivre pour le test

Ce dépôt se vérifie de deux façons : `scripts/check_setup.py` parle aux humains
(lignes OK, ATTENTION, ERREUR) et `pytest` parle à la machine. Les étapes 0 à 4
ci-dessous décrivent les contrôles du TP1; les TP suivants ont ajouté des tests,
donc le nombre total de tests a évolué. La CI ajoute aussi Ruff, mypy, la
couverture de l'API et un test de la roue installée hors du dépôt.

Suivez les six étapes dans l'ordre. Chaque étape donne le résultat attendu : si vous obtenez autre chose, la section « Lire un échec » à la fin dit quoi corriger.

## Étape 0. Référence historique du kit TP1 fraîchement décompressé

Avant toute installation, dans le dossier `sentiment-app` :

```bash
python -m venv .venv
source .venv/bin/activate          # Windows PowerShell : .venv\Scripts\Activate.ps1
pip install pandas scikit-learn pytest
pytest -q
```

Résultat attendu : **3 failed, 31 passed, 4 skipped**.

C'est normal, et c'est le point de départ du TP :

- les 3 échecs sont dans `tests/test_cadrage.py` : les fiches de cadrage sont vides (partie A) ;
- les 4 tests ignorés attendent un dépôt Git : 3 dans `tests/test_git_history.py`, 1 dans `tests/test_environment.py` (`test_no_real_env_file_committed`) ;
- les 31 tests verts confirment que la structure, les paquets et le `.gitignore` sont en place.

Ce résultat décrit le kit initial du TP1, pas la version complète actuelle du
dépôt. Ne vous attendez pas à retrouver ces nombres en exécutant cette étape
sur le dépôt qui contient déjà les TP2 à TP6.

## Étape 1. Installer l'environnement complet

```bash
bash scripts/setup.sh                                          # Linux, macOS, Git Bash
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1     # Windows
```

Le script vérifie Python, crée `.venv`, installe `requirements.txt`, écrit `requirements.lock`, puis lance le diagnostic. Comptez 5 à 10 minutes la première fois.

## Étape 2. Lire le diagnostic

```bash
python scripts/check_setup.py
```

Le script imprime cinq blocs : Python, Paquets, Structure du dépôt, Git, Fiches de cadrage, puis un résumé `N erreur(s), M avertissement(s)`. Il renvoie le code de sortie 1 s'il reste une erreur.

| Ligne | Sens |
| --- | --- |
| `OK` | rien à faire |
| `ATTENTION` | ne bloque pas; corriger, sauf l'avertissement de version Python si Python n'est pas 3.11 |
| `ERREUR` | bloque : venv non activé, paquet absent, dossier manquant, pas de dépôt Git, `.venv/` suivi par Git |

Objectif : `0 erreur(s)`. Avec Python 3.11, viser aussi `0 avertissement(s)`.
Un avertissement de version Python est toléré si vous utilisez une autre
version; les autres avertissements doivent être résolus.

## Étape 3. Tester la partie A, les fiches de cadrage

```bash
pytest tests/test_cadrage.py -q
```

Résultat attendu une fois les trois fiches remplies : **13 passed** dans le
dépôt actuel (les 12 contrôles du kit TP1 et le contrôle ajouté contre les
marqueurs de conflit Git). Les quatre contrôles du kit sont :

1. trois fichiers `docs/cadrage/cas*.md` existent ;
2. les huit rubriques obligatoires sont présentes dans chaque fiche ;
3. chaque rubrique contient au moins une phrase (20 caractères hors consigne et cases à cocher) ;
4. exactement une case `- [x]` est cochée, et la justification cite au moins deux critères parmi `(a)`, `(b)`, `(c)`, `(d)`.

## Étape 4. Tester la partie B, l'environnement et le dépôt

```bash
pytest tests/test_environment.py -q     # attendu : 23 passed
pytest tests/test_git_history.py -q     # attendu : 3 passed
```

`test_git_history.py` exige deux auteurs de commits distincts, un par membre du binôme. Tant qu'un seul membre a commité :

```text
1 auteur(s) de commits, 2 attendus (un par membre du binôme) : ['Membre A']
```

Vérifiez qui a commité avec `git shortlog -sn --all`. Si les deux noms sont identiques, chacun corrige son identité avec `git config --global user.name "Prénom Nom"` puis refait un commit.

## Étape 5. Tout lancer, comme la CI

```bash
pytest -q
```

Les **38 tests** (23 + 12 + 3) correspondent au total historique du kit TP1,
pas au nombre actuel de contrôles ciblés ni à la suite complète. Lors de la
dernière vérification de ce dépôt (4 décembre 2026), `pytest -q` a donné
**134 passed, 3 xfailed**. La découverte est limitée au dossier `tests/` afin
de ne pas collecter les tests des anciens kits locaux ignorés par Git.
Le résultat peut changer si de nouveaux tests sont ajoutés.

Pour reproduire localement les principaux contrôles de la CI :

```bash
ruff check .
mypy api
pytest -q --cov=api --cov-report=term-missing --cov-fail-under=95
```

Le workflow `.github/workflows/ci.yml` s'exécute en Python 3.11. Il prépare
aussi le modèle de démonstration et construit puis installe la roue dans un
environnement séparé. Consultez le workflow pour la séquence complète.

## Étape 5 bis. Vérifier Docker/Compose (complément)

Le TP6 officiel porte sur le packaging Python (`sentiment_app` et la roue).
Docker/Compose est présenté comme un sujet ultérieur dans l'énoncé du TP4 ;
ces vérifications sont donc un complément, pas une partie du TP6 packaging.

Ces tests nécessitent Docker Desktop avec l'état **Engine running**. La
configuration peut être vérifiée sans démarrer le moteur :

```powershell
docker compose config --quiet
```

Quand le moteur est démarré, depuis la racine du dépôt :

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
$env:API_PORT = "18080"
$env:UI_PORT = "18501"
try {
    docker compose up -d --build --wait
    if ($LASTEXITCODE -ne 0) { throw "docker compose up a échoué" }
    .\.venv\Scripts\python.exe scripts\smoke_test.py
    if ($LASTEXITCODE -ne 0) { throw "Le test de réception a échoué" }
}
finally {
    docker compose down
    Remove-Item Env:API_PORT, Env:UI_PORT -ErrorAction SilentlyContinue
}
```

Le test de réception doit annoncer **9/9**. Les ports 18080 et 18501 sont
utilisés ici parce que le port 8000 est déjà occupé par un conteneur Airbyte;
ne l'arrêtez pas pour exécuter ce test. Les tests statiques associés se
lancent avec `pytest -q tests/test_api.py tests/test_tp6_conformite.py`
(dernière vérification : **32 passed**).

**Résultats vérifiés le 4 décembre 2026 sur ce poste :** Docker Engine répond
`linux`; `docker compose config --quiet` est valide; le test de réception a
réussi **9/9** sur les ports 18080 et 18501. La suite complète a donné
**134 passed, 3 xfailed**. Ruff et mypy passent également.

Les mesures v2/v3 du cache sont faites : après un changement de code,
`pip install` reste `CACHED`; un changement de `requirements-api.txt` le
relance (43,92 s). Le profil MLflow a répondu HTTP 200 et le volume nommé a
persisté après `down`. Le build v1 du dépôt complet n'a pas été lancé pour ne
pas transmettre le vrai `.env` ni le `.venv` local (près de 2 Go). À la place,
un contexte de travail assaini (599 791 octets) a été construit avec un `.env`
factice et un marqueur `.venv` : `COPY . .` les a inclus, `/health` a répondu
200, le build initial avec couches en cache a pris 22,00 s, et le rebuild après
changement d'API a relancé `pip install` en 133,17 s. Ces mesures ne sont pas
celles du contexte complet avec les fichiers locaux exclus. Le compte rendu
détaillé et les résultats sont dans `docs/RAPPORT_DOCKER_COMPOSE.md`.

## Étape 6. Refaire le test de l'enseignant

La note se joue sur un clone frais : reproduisez-le dans un autre dossier.
Le dépôt du binôme est `manalnaaim/TP1_TP6_rania_manal`.

```bash
cd /tmp
git clone https://github.com/manalnaaim/TP1_TP6_rania_manal.git verif
cd verif
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install -r requirements-dev.txt
pip install "scikit-learn==1.5.*"
python src/make_demo.py
python src/train.py
python scripts/check_setup.py
pytest -q
```

Si cette suite passe sans intervention manuelle, le TP est rendu. Supprimez ensuite le dossier `verif`.

Sous Windows PowerShell, utilisez plutôt :

```powershell
$verify = Join-Path $env:TEMP "sentiment-app-verif"
git clone https://github.com/manalnaaim/TP1_TP6_rania_manal.git $verify
Set-Location $verify
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip install "scikit-learn==1.5.*"
.\.venv\Scripts\python.exe src/make_demo.py
.\.venv\Scripts\python.exe src/train.py
.\.venv\Scripts\python.exe scripts/check_setup.py
.\.venv\Scripts\python.exe -m pytest -q
```

## Lire un échec

| Message | Cause | Correction |
| --- | --- | --- |
| `test_virtualenv_active` échoue | pytest lancé hors du venv | activer le venv, ou `.venv/bin/python -m pytest` |
| `ModuleNotFoundError: pandas` | venv non activé, ou pip d'un autre Python | `which python`, puis `python -m pip install -r requirements.txt` |
| `rubriques vides ou trop courtes : cas2-reglement.md / Justification` | rubrique laissée vide | remplir la rubrique nommée dans le message |
| `cocher exactement une approche` | zéro ou deux cases `- [x]` | une seule approche par fiche |
| `la justification doit citer au moins deux critères` | justification sans les lettres de la grille | écrire explicitement `(a)`, `(c)`, etc. |
| `auteur(s) de commits, 2 attendus` | un seul membre a commité, ou même `user.name` | `git config --global user.name`, puis un vrai commit par membre |
| `.venv/ a été commité au moins une fois` | `.venv/` est entré dans l'historique | `git rm -r --cached .venv`, commit ; si l'historique est pollué, recommencer le dépôt |
| Tests Git ignorés alors que le dépôt est sur GitHub | les tests tournent hors du dossier du dépôt, ou `.git/` absent | lancer pytest depuis la racine du dépôt cloné |

## Résumé des états

| État | check_setup.py | pytest |
| --- | --- | --- |
| Kit TP1 initial, pas de dépôt Git, fiches vides (référence historique) | 1 erreur, 3 avertissements | 3 failed, 31 passed, 4 skipped |
| TP1 initialisé, un seul auteur, fiches vides (référence historique) | 0 erreur, 4 avertissements | 4 failed, 34 passed |
| Fin du TP1 : fiches remplies, deux auteurs | 0 erreur, 0 avertissement (Python 3.11) | 38 tests du kit TP1 passés |
| Suite actuelle vérifiée le 4 décembre 2026 | 0 erreur, 1 avertissement de version Python | 134 passed, 3 xfailed |
