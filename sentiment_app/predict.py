#!/usr/bin/env python
"""Prédiction unitaire : la fonction que l'API de la semaine 3 appellera."""
import os
import sys
from functools import lru_cache
from pathlib import Path
from typing import TypedDict

import joblib

RACINE = Path(__file__).resolve().parents[1]


class PredictionBrute(TypedDict):
    label: str
    score: float


def chemin_modele() -> Path:
    """MODEL_PATH, puis SENTIMENT_MODELE, sinon le modèle entraîné dans le dépôt."""
    chemin = os.environ.get("MODEL_PATH") or os.environ.get("SENTIMENT_MODELE")
    return Path(chemin) if chemin else RACINE / "models" / "sentiment.joblib"


MODEL_PATH = chemin_modele()
MODELE = MODEL_PATH


@lru_cache(maxsize=1)
def charger_modele():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"models/sentiment.joblib absent : {MODEL_PATH}. "
            "Lancez python src/train.py, ou indiquez son chemin dans MODEL_PATH "
            "ou SENTIMENT_MODELE."
        )
    return joblib.load(MODEL_PATH)


def predict(texte: str) -> PredictionBrute:
    """Renvoie {'label': 'positive'|'negative', 'score': float}."""
    if not isinstance(texte, str) or not texte.strip():
        raise ValueError("texte vide")
    pipeline = charger_modele()
    etiquette = pipeline.predict([texte])[0]
    score = float(pipeline.predict_proba([texte]).max())
    return {"label": etiquette, "score": round(score, 4)}


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    resultat = predict(" ".join(sys.argv[1:]))
    print(f"{resultat['label']} (confiance {resultat['score']:.0%})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())