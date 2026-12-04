# Semaine 3 : l'API, notes du binôme

## 1. Pourquoi l'API refuse-t-elle de démarrer sans `models/sentiment.joblib`, plutôt que de démarrer et de répondre 503 ?

Quand on a testé le contrôle T20 (en renommant le modèle), on a vu que l'API
échouait au démarrage avec une `FileNotFoundError` et que
`Application startup failed` s'affichait dans le terminal.

On préfère ce comportement : l'application n'est pas déclarée prête sans son
modèle, et le problème apparaît avant de recevoir du trafic. Il faut vérifier
que le fichier est présent et, s'il manque, relancer `python src/train.py`.
Une fois l'API démarrée, une absence de classifieur dans son état renvoie tout
de même 503.

## 2. Un texte vide est refusé deux fois : par Pydantic, puis par `predict()`. Est-ce redondant ?

Oui, il y a deux protections. Le schéma Pydantic refuse une requête HTTP
invalide, notamment un texte vide après `strip()`. La fonction `predict()`
du TP2 garde aussi cette validation lorsqu'elle est appelée directement
depuis Python, sans passer par l'API.

Le schéma est responsable du 422 HTTP pour une entrée invalide. Au TP4, les
tests ont aussi révélé qu'une `ValueError` levée par le modèle était
incorrectement transformée en 422. Ce traitement a été retiré : une panne du
modèle renvoie 500, tandis que les erreurs de validation de la requête restent
des 422.