"""Raccord entre l'API et le modèle entraîné au TP2.

L'API n'entraîne rien et ne connaît pas scikit-learn : elle appelle la fonction
predict() de sentiment_app, qui charge models/sentiment.joblib une seule fois.
"""
from typing import TypedDict

from api.schemas import Label
from sentiment_app.predict import charger_modele, chemin_modele
from sentiment_app.predict import predict as _predict

MODEL_PATH = chemin_modele()

__all__ = ["MODEL_PATH", "Resultat", "SentimentClassifier", "load_model"]

SEUIL_ABSTENTION = 0.60
ETIQUETTES_MODELE: dict[str, Label] = {
    "pos": "POSITIVE",
    "positive": "POSITIVE",
    "neg": "NEGATIVE",
    "negative": "NEGATIVE",
}


class Resultat(TypedDict):
    label: Label
    score: float
    text: str


class SentimentClassifier:
    """Enveloppe du modèle TP2 avec l'interface attendue par l'API."""
    model_name = "tfidf-logreg (TP2, models/sentiment.joblib)"

    def __init__(self) -> None:
        modele = charger_modele()
        classes = getattr(modele, "classes_", None)
        if classes is None:
            raise ValueError("Le modèle chargé ne définit pas ses classes.")
        classes_modele = {str(classe).lower() for classe in classes}
        classes_inattendues = classes_modele - ETIQUETTES_MODELE.keys()
        if not classes_modele or classes_inattendues:
            raise ValueError(f"Le modèle contient des classes inattendues : {classes_inattendues}")

    def predict(self, text: str) -> Resultat:
        r = _predict(text)
        label_brut = r["label"].lower()
        try:
            label = ETIQUETTES_MODELE[label_brut]
        except KeyError as erreur:
            raise ValueError(f"Le modèle a renvoyé une classe inattendue : {label_brut}") from erreur

        score = r["score"]
        if score < SEUIL_ABSTENTION:
            label = "INDETERMINE"

        return {"label": label, "score": score, "text": text[:100]}


def load_model() -> SentimentClassifier:
    return SentimentClassifier()