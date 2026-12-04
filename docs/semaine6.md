# Semaine 6 : le paquet, notes du binôme

## 1. Pourquoi le modèle n'est-il pas dans la roue ? Comment le paquet le trouve-t-il ?

Le modèle n'est pas inclus dans la roue afin de séparer le cycle de vie du
code de celui du modèle : on peut réentraîner ou remplacer le modèle sans
rebâtir le paquet. Le modèle de démonstration local pèse environ 12 Ko; ici,
la séparation est surtout architecturale, et non une nécessité de taille.

Pour que le paquet charge un modèle hors du dépôt, on lui fournit son chemin
avec `SENTIMENT_MODELE` (ou `MODEL_PATH`, prioritaire pour l'API). Lors de
l'essai de la roue dans un environnement temporaire, la prédiction fonctionnait
une fois cette variable définie vers le fichier `.joblib` externe.

## 2. Qu'est-ce qui a changé dans api/model.py quand predict() est entré dans le paquet, et pourquoi est-ce mieux ?

Avant, `api/model.py` modifiait `sys.path` pour faire chercher `predict.py`
dans `src/`. Cette dépendance au chemin du dépôt ne convenait pas à une
installation normale.

Après le déplacement de `predict.py` dans `sentiment_app/`, l'API utilise
`from sentiment_app.predict import ...`. C'est un import de paquet standard;
elle ne modifie plus le chemin de Python. Le test
`test_l_api_ne_bricole_plus_le_chemin_de_python` vérifie ce point.

## 3. La roue installée hors du dépôt : qu'a-t-il fallu lui fournir, et pourquoi scikit-learn est-il épinglé dans pyproject.toml ?

Il a fallu fournir le chemin du modèle avec `SENTIMENT_MODELE`, comme indiqué
à la question 1.

Un modèle sérialisé peut être incompatible avec une autre version de
scikit-learn. Le paquet déclare donc `scikit-learn>=1.5,<1.6`; la CI entraîne
et relit le modèle dans la même plage de versions.