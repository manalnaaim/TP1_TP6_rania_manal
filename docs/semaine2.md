# Semaine 2 : entraînement, évaluation, décision

Résultats reproduits le 4 décembre 2026 avec les scripts du dépôt. Le fichier
versionné `models/metrics.json` conserve les métriques du jeu de démonstration;
le modèle Allociné et ses mesures ont été évalués localement sans remplacer
cet artefact.

## 1. Nos chiffres

| Mesure | Démonstration (290 avis) | Allociné (20 000 avis) |
| --- | --- | --- |
| Avis en test | 58 | 4 000 |
| Accuracy | 0.8793 | 0.9205 (3 682/4 000 corrects) |
| F1 macro | 0.879 | 0.920 |
| Rappel sur la classe négative | 0.931 | 0.911 |
| Erreurs sur le jeu de test | 7 | 318 |

Les résultats reproduits correspondent aux contrôles indiqués dans l'énoncé :
F1 macro 0.879 en démo, 0.920 sur Allociné, 7 erreurs en démo et 318 sur
Allociné. L'entraînement Allociné affiche un avertissement SciPy,
`OptimizeWarning: Unknown solver options: iprint`. Les versions observées sont
scikit-learn 1.5.2 et SciPy 1.18.1. Cet avertissement signale une option de
solveur inconnue; il ne démontre pas à lui seul la cause d'écarts obtenus dans
d'autres environnements. Nous n'avons pas modifié les seuils.

## 2. Lecture des trois erreurs (démo)

Les trois avis mal classés affichés par `evaluate.py` :
- « Taille trop petite et retour payant au déballage, sauf que ensuite produit conforme à la d... » (positif prédit négatif)
- « Commande jamais reçue et remboursement en attente au début, sauf que ensuite je recommande... » (positif prédit négatif)
- « Service impeccable et livraison en avance sur le papier, sauf que ensuite produit cassé à... » (négatif prédit positif)

**Ce qu'ils ont en commun** : ces trois avis sont **mitigés**. Ils contiennent
des indices positifs et négatifs, mais l'étiquette suit la proposition finale.
Le générateur alterne les étiquettes et choisit les propositions dans des
listes; il ne crée pas des paires garanties ayant exactement les mêmes mots
dans un ordre inversé.

Le pipeline TF-IDF utilise des unigrammes et des bigrammes : il peut donc
capturer certains ordres locaux, contrairement à un modèle limité aux seuls
mots isolés. En revanche, la régression logistique combine ces caractéristiques
de façon linéaire et ne modélise pas explicitement la portée d'un retournement
comme « sauf que ensuite » sur une proposition complète. Ces exemples montrent
la limite du modèle pour interpréter la structure et le sens global d'un avis,
pas une absence totale d'information sur l'ordre des mots. Pour mieux traiter
ces relations de sens, une piste ultérieure est d'évaluer des représentations
contextuelles comme les embeddings, comme prévu dans la suite du cours.

## 3. Décision

Les seuils du modèle et de la fiche de cadrage sont vérifiés :
- **Seuil technique** (`train.py`) : F1 macro ≥ 0,85 → les deux modèles le passent (0.879 et 0.920).
- **Seuil métier** (fiche de cadrage cas 3) : accuracy ≥ 0,85 et rappel négatif ≥ 0,90 → les deux modèles dépassent ces seuils sur nos mesures.

**Décision** : nous acceptons le modèle de démonstration pour l'API de la semaine 3, car il est reproductible et dépasse les deux seuils. Le modèle Allociné est meilleur en F1 macro mais nous notons que le rappel négatif est proche du seuil, et que le décalage de domaine le rend inutilisable pour des avis de commerce.

## 4. Limites constatées

- **Décalage de domaine** : avec le modèle Allociné, l'avis « Livraison rapide, produit conforme, très satisfait » ressort `negative (confiance 50 %)`. Le vocabulaire du commerce est absent du corpus de films, et la confiance proche de 50 % signale l'incertitude.
- **Avis mitigés** : le modèle peut mal interpréter la relation entre deux propositions opposées et la conclusion portée par la dernière. Les bigrammes ne suffisent pas toujours à représenter cette structure.
- **Dépendances numériques** : l'entraînement Allociné affiche l'avertissement SciPy `Unknown solver options: iprint` avec scikit-learn 1.5.2 et SciPy 1.18.1. Nous l'avons observé sans échec d'entraînement; nous ne l'attribuons pas aux métriques sans preuve.