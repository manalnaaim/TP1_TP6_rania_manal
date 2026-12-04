# Rapport TP Spring Boot

## Résultats des contrôles J0 à J8

| Contrôle | Commande | Obtenu | Conforme |
| --- | --- | --- | --- |
| J0 | `java -version` et `GET /v1/health` | Java 21, API OK | ✅ |
| J1 | `mvnw.cmd test` | 2 tests sur 21 | ✅ |
| J2 | `mvnw.cmd test "-Dtest=SentimentClientTest"` | 3 tests sur 4 | ✅ |
| J3 | `mvnw.cmd test "-Dtest=SentimentClientTest"` | 4 tests sur 4 | ✅ |
| J4 | `mvnw.cmd test "-Dtest=AvisControllerTest"` | 12 tests sur 12 | ✅ |
| J5 | `mvnw.cmd test` | 21 tests sur 21 (26 avec 5 ignorés) | ✅ |
| J6 | `e2e_spring.ps1` | 6 vérifications OK | ✅ |
| J7 | `e2e_spring.ps1` (ApiReelleTest) | 5 tests sur 5 | ✅ |
| J8 | `e2e_spring.ps1 -Transport httpurlconnection` et `-Transport jdk-defaut` | `httpurlconnection` : échec attendu sur la clé erronée (500 au lieu de 502) ; `jdk-defaut` : 5 vérifications échouées et avertissements Uvicorn | ✅ |

## Réponses aux six questions

### 1. Avec `httpurlconnection` et une clé de service erronée, quel statut le service Java renvoie-t-il ? Quelle exception trouvez-vous dans `java-cle.log` ? Pourquoi le code `NON_AUTHENTIFIE` est-il perdu ?

Avec `httpurlconnection`, le service Java renvoie 500 (Internal Server Error) au lieu de 502. Dans `java/avis-service/target/e2e/java-cle.out`, l'exception observée est `java.net.HttpRetryException: cannot retry due to server authentication, in streaming mode`. La réponse d'erreur 401 de l'API Python n'est pas lue par le convertisseur JSON : cette exception survient pendant la lecture du corps, avant que `codeErreur()` puisse extraire `NON_AUTHENTIFIE`. L'exception n'étant pas convertie en `SentimentApiException`, Spring renvoie 500.

### 2. Avec `jdk-defaut`, quel avertissement uvicorn écrit-il ? Pourquoi les tests avec `MockRestServiceServer` passaient-ils quand même ?

Avec `jdk-defaut`, `java/avis-service/target/e2e/uvicorn.err` contient les avertissements `Unsupported upgrade request.` et `Invalid HTTP request received.` Le client HTTP du JDK utilise par défaut HTTP/2, alors que le serveur Uvicorn de l'exercice attend HTTP/1.1 ; les requêtes ne sont donc pas interprétées correctement. Les tests avec `MockRestServiceServer` passent quand même parce qu'ils interceptent et simulent les échanges HTTP sans ouvrir de connexion réseau réelle : ils ne testent pas la compatibilité du protocole avec Uvicorn. Lors de l'exécution observée, le scénario `jdk-defaut` a échoué à cinq vérifications.

### 3. Pourquoi une clé refusée par l'API Python devient-elle un 502 pour le client du service Java, et non un 401 ?

Parce que la clé utilisée est celle du service Java (configurée dans `SENTIMENT_API_KEY`). Si elle est refusée, c'est une erreur de configuration du serveur (l'exploitant doit corriger la clé), pas une erreur du client final. Le client final n'a pas à connaître les détails d'authentification entre services. Le 502 (Bad Gateway) indique que le service en amont a refusé la requête, et c'est à l'exploitant d'agir.

### 4. Le record `Prediction` porte `@JsonIgnoreProperties(ignoreUnknown = true)`. Quelle évolution de l'API Python cela rend-il sans danger ? Quelle évolution casserait quand même le service Java, et comment l'API doit-elle la publier ?

Cela rend sans danger l'ajout de nouveaux champs dans la réponse de l'API Python (par exemple un champ `confidence_level`). Le service Java les ignore et continue de fonctionner. En revanche, si l'API Python renomme ou supprime un champ existant (`label`, `score`, `text`), le service Java casserait (le champ serait `null` ou une erreur de désérialisation). L'API doit publier ces changements comme des évolutions majeures (version majeure, par exemple `/v2/predict`), et prévenir les clients.

### 5. Faut-il ajouter l'origine du service Java à `CORS_ORIGINS` de l'API Python ? Justifiez.

Non, ce n'est pas nécessaire. CORS (Cross-Origin Resource Sharing) est une restriction appliquée par les **navigateurs**, pas par les serveurs. Le service Java n'est pas un navigateur : il fait des requêtes HTTP directes, sans vérification CORS. Donc l'origine du service Java n'a pas besoin d'être dans `CORS_ORIGINS`.

### 6. Pourquoi deux délais (connexion 3 s, lecture 10 s) ? Que se passerait-il, pour les clients du service Java, si l'API Python restait bloquée sans délai de lecture ?

Deux délais parce que la connexion TCP est généralement rapide (3 s suffisent), alors que le traitement d'une requête comme le chargement du modèle ou prédiction peut prendre plus de temps (10 s). Sans délai de lecture, si l'API Python restait bloquée (par exemple un deadlock), le service Java attendrait indéfiniment, et tous ses clients seraient bloqués aussi (threads épuisés). Le délai de lecture permet de libérer les ressources et de renvoyer une erreur 503 au client.