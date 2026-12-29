# Semaine 4 : tests approfondis et qualité, notes du binôme

## 1. Couverture

Pour reconstruire le point de départ T21, le commit de fin TP3 `f58ca9e` a été
placé dans un worktree temporaire, puis le kit TP4 et le modèle de démonstration
ont été préparés. Les fichiers de configuration pytest et Git ont été repris
de l'état de travail actuel pour éviter les marqueurs de conflit historiques
et l'analyse des copies de kits. Le dépôt de travail n'a pas été modifié. Sur
Python 3.12.9, `pytest --cov=api --cov-report=term-missing` a mesuré **91 %**
(69 instructions, 6 manquantes). Les lignes non couvertes de `api/main.py`
étaient :

- ligne 49 : réponse 503 quand le classifieur n'est pas chargé ;
- lignes 77–79 : traitement des pannes de prédiction et choix entre 422 et 500 ;
- lignes 85–87 : lancement direct du serveur par le bloc `__main__`, qui ne
  s'exécute pas sous pytest.

Le test T21 a donné **1 failed, 51 passed, 7 skipped** : l'échec attendu est
`test_jeu_or_complet`, car le jeu d'or fourni est vide à cette étape. Le nombre
de tests ignorés dépend de l'environnement; le guide de marche à suivre donne
un résultat de référence différent.

Après les tests et corrections, le contrôle du 4 décembre 2026
`pytest -q --cov=api --cov-report=term-missing --cov-fail-under=95` a donné
**100 %** : 137 instructions mesurées, aucune ligne manquante dans `api/`,
dont les modules `main`, `model`, `schemas`, `securite` et `v1`. Aucune ligne
n'est exclue avec `pragma: no cover`.

## 2. Défauts trouvés

| Symptôme | Test qui le révèle | Correction |
| --- | --- | --- |
| Un texte composé d'espaces n'avait pas le même format de refus que les autres textes invalides. | `test_frontieres_du_contrat[texte-espaces]` | Le validateur Pydantic refuse le texte vide après `strip()`. |
| Une `ValueError` levée par le modèle était convertie en 422 au lieu d'une panne serveur. | `test_panne_du_modele_valueerror` | Les exceptions du modèle donnent 500; leur détail interne n'est pas renvoyé au client. |
| La vérification des classes inspectait le chemin du modèle, pas le modèle chargé, et ne s'exécutait donc pas. | `test_classes_modele_inattendues_refusent_le_demarrage` et `test_modele_sans_classes_refuse_le_demarrage` | Le modèle chargé est vérifié au démarrage; les classes hors correspondance font échouer le démarrage. |
| Une sortie du modèle avec une classe inconnue pouvait devenir une abstention silencieuse. | `test_prediction_avec_classe_inconnue_est_signalee` | La correspondance explicite signale cette sortie par `ValueError`. |

## 3. Seuil d'abstention

Mesures de `python src/courbe_seuil.py` sur les 58 avis de démonstration :

| Seuil | Avis traités automatiquement | Exactitude sur ces avis | Erreurs | Avis envoyés à un humain |
| --- | ---: | ---: | ---: | ---: |
| 0,50 | 58 (100 %) | 0,879 | 7 | 0 |
| 0,60 | 42 (72 %) | 0,952 | 2 | 16 |
| 0,70 | 37 (64 %) | 1,000 | 0 | 21 |

Nous retenons 0,70 : par rapport à 0,60, cela réduit les erreurs restantes
de 2 à 0, au prix de cinq avis supplémentaires envoyés à une personne.

## 4. Jeu d'or

Après le passage du seuil d'abstention à 0,70, `pytest -q tests/test_jeu_or.py`
ne signale plus d'erreur franche. Le bilan est de **4 avis correctement
classés, 16 abstentions et 0 erreur franche** : les trois cas auparavant
déclarés connus sont envoyés à une personne plutôt que classés à tort. Les
avis restent dans le jeu d'or et leurs étiquettes n'ont pas été changées.

## 5. Outils statiques

À la vérification du 4 décembre 2026, `ruff check .` répond **All checks
passed!** et `mypy api` répond **Success: no issues found in 6 source files**.
Sur le rejeu isolé du point de départ T21, Ruff a signalé **11 violations** et
`mypy api` **aucune** (`Success: no issues found in 4 source files`). Aucun des
quatre défauts fonctionnels du tableau n'a été identifié par ces outils :
Ruff signalait notamment la chaîne d'exceptions, mais pas le mauvais code HTTP
renvoyé par le modèle. Les tests fonctionnels restent nécessaires pour
détecter les défauts de contrat et de comportement. Le hook pre-commit a été
installé dans le dépôt local; un commit d'essai contenant un import inutilisé
a été refusé par Ruff dans un dépôt temporaire, sans créer de commit dans ce
dépôt.
