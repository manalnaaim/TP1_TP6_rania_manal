import asyncio

import pytest
from fastapi import HTTPException, Request
from fastapi.testclient import TestClient

from api.main import app, http_exception_handler
from api.model import SentimentClassifier, charger_modele


# D.1 : Démarrage réel
def test_demarrage_reel_charge_le_modele():
    """D.1 : un client ouvert par « with » exécute le lifespan."""
    with TestClient(app) as client:
        r = client.get("/health")
        assert r.status_code == 200
        assert "OK" in r.json()["status"]
        assert "tfidf-logreg" in r.json()["model"]

# D.2 : Modèle absent
def test_modele_absent(monkeypatch):
    """D.2 : le modèle absent fait échouer le démarrage."""
    import joblib
    # On simule un fichier introuvable en forçant joblib.load à lever une exception
    monkeypatch.setattr(joblib, "load", lambda path: (_ for _ in ()).throw(FileNotFoundError("Modèle introuvable")))
    
    # On vide le cache pour forcer un rechargement
    charger_modele.cache_clear()
    
    with pytest.raises(FileNotFoundError):
        charger_modele()

# D.3 : Modèle non chargé
def test_modele_non_charge():
    """D.3 : si le modèle est retiré de app.state, l'API répond 503."""
    with TestClient(app) as client:
        # On sauvegarde l'état actuel
        modele_sauvegarde = app.state.classifier
        del app.state.classifier
        
        r_health = client.get("/health")
        assert r_health.status_code == 503
        
        r_predict = client.post("/predict", json={"text": "Bonjour"})
        assert r_predict.status_code == 503
        
        # On remet le modèle en place
        app.state.classifier = modele_sauvegarde

# D.4 : Modèle en panne
def test_panne_du_modele_runtimeerror(monkeypatch):
    """D.4 : une panne RuntimeError répond 500."""
    class ModeleEnPanne:
        def predict(self, text):
            raise RuntimeError("bug interne")
            
    with TestClient(app) as client:
        monkeypatch.setattr(app.state, "classifier", ModeleEnPanne())
        r = client.post("/predict", json={"text": "Bonjour"})
        assert r.status_code == 500
        assert "bug interne" not in r.text

def test_panne_du_modele_valueerror(monkeypatch):
    """D.4 : une panne ValueError répond aussi 500 (depuis D.5)."""
    class ModeleEnPanne:
        def predict(self, text):
            raise ValueError("bug interne")
            
    with TestClient(app) as client:
        monkeypatch.setattr(app.state, "classifier", ModeleEnPanne())
        r = client.post("/predict", json={"text": "Bonjour"})
        assert r.status_code == 500
        assert "bug interne" not in r.text


def test_classes_modele_inattendues_refusent_le_demarrage(monkeypatch):
    """Un modèle qui introduit une classe inconnue ne doit pas être servi."""
    import api.model as model_module

    class ModeleAvecClasseInconnue:
        classes_ = ["negative", "neutral", "positive"]

    monkeypatch.setattr(model_module, "charger_modele", lambda: ModeleAvecClasseInconnue())

    with pytest.raises(ValueError, match="classes inattendues"):
        SentimentClassifier()


def test_modele_sans_classes_refuse_le_demarrage(monkeypatch):
    """Un objet incompatible sans métadonnées de classes ne doit pas être servi."""
    import api.model as model_module

    monkeypatch.setattr(model_module, "charger_modele", lambda: object())

    with pytest.raises(ValueError, match="ne définit pas ses classes"):
        SentimentClassifier()


def test_prediction_avec_classe_inconnue_est_signalee(monkeypatch):
    """Une sortie qui contredit les classes annoncées ne devient pas une abstention."""
    import api.model as model_module

    class ModeleBinaire:
        classes_ = ["negative", "positive"]

    monkeypatch.setattr(model_module, "charger_modele", lambda: ModeleBinaire())
    monkeypatch.setattr(
        model_module,
        "_predict",
        lambda text: {"label": "neutral", "score": 0.9},
    )

    with pytest.raises(ValueError, match="classe inattendue"):
        SentimentClassifier().predict("Texte de test")


def test_securite_lit_les_cles_de_l_environnement(monkeypatch):
    """Les clés configurées sont extraites de API_KEYS."""
    from api.securite import _lire_cles

    monkeypatch.setenv("API_KEYS", "cle-a:lecture, cle-b:ecriture")
    assert _lire_cles() == {"cle-a", "cle-b"}


def test_securite_utilise_les_cles_de_developpement_sans_configuration(monkeypatch):
    from api.securite import _lire_cles

    monkeypatch.delenv("API_KEYS", raising=False)

    assert _lire_cles() == {"cle-client", "cle-service-secret"}


def test_erreur_api_v1_est_sans_details_internes(monkeypatch):
    """La route v1 ne révèle pas le détail d'une panne du modèle."""
    monkeypatch.setattr("api.securite.CLES_AUTORISEES", {"cle-test"})

    def panne_modele():
        raise RuntimeError("secret interne")

    monkeypatch.setattr("api.v1.load_model", panne_modele)
    with TestClient(app) as client:
        reponse = client.post(
            "/v1/predict",
            headers={"X-API-Key": "cle-test"},
            json={"text": "Avis de test"},
        )

    assert reponse.status_code == 500
    assert "secret interne" not in reponse.text


def test_route_inconnue_conserve_son_erreur_404():
    """Une route absente est une erreur client, pas une erreur interne."""
    with TestClient(app) as client:
        reponse = client.get("/route-inconnue")

    assert reponse.status_code == 404
    assert reponse.json() == {"detail": "Not Found"}


def test_http_exception_detail_est_preserve():
    """Une HTTPException sans enveloppe applicative garde son détail et son statut."""
    request = Request({
        "type": "http",
        "method": "GET",
        "path": "/test",
        "headers": [],
        "query_string": b"",
        "server": ("test", 80),
        "client": ("test", 1),
        "scheme": "http",
    })
    response = asyncio.run(
        http_exception_handler(request, HTTPException(status_code=418, detail="requête refusée"))
    )

    assert response.status_code == 418
    assert response.body == b'{"detail":"requ\xc3\xaate refus\xc3\xa9e"}'