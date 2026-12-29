"""Sources explicitement approuvées pour le contexte envoyé au modèle."""
from __future__ import annotations

import os

SOURCES_PAR_DEFAUT = frozenset({"Chapitre4_support.md", "TP7_prerequis.md"})


def sources_approuvees() -> frozenset[str]:
    configured = os.getenv("RAG_SOURCES_APPROUVEES")
    if configured is None:
        return SOURCES_PAR_DEFAUT
    sources = frozenset(nom.strip() for nom in configured.split(",") if nom.strip())
    if not sources:
        raise ValueError("RAG_SOURCES_APPROUVEES doit contenir au moins une source approuvée.")
    return sources
