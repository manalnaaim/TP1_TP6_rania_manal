"""Appel LLM avec sortie JSON validée par un schéma Pydantic, et relance ciblée."""
from __future__ import annotations

import json
import re
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from llm.client import LLMClient

T = TypeVar("T", bound=BaseModel)

CONSIGNE_FORMAT = (
    "Réponds UNIQUEMENT par un objet JSON valide, sans texte autour, "
    "avec les champs décrits ci-dessous. Respecte exactement les noms de champs, sans "
    "ajouter de ponctuation aux clés. Ne renvoie jamais le schéma lui-même, "
    "uniquement une réponse remplie :\n{schema}"
)


def _extraire_json(brut: str) -> str:
    """Extrait un objet JSON même si Ollama ajoute du texte ou des balises."""
    texte = brut.strip()
    texte = re.sub(r"^```(?:json)?\s*", "", texte, flags=re.IGNORECASE)
    texte = re.sub(r"\s*```$", "", texte)
    debut = texte.find("{")
    fin = texte.rfind("}")
    if debut >= 0 and fin >= debut:
        return texte[debut:fin + 1]
    return texte


def _valider_json(schema: type[T], brut: str) -> T:
    donnees = json.loads(_extraire_json(brut))
    if isinstance(donnees, dict) and isinstance(donnees.get("citations"), list):
        for citation in donnees["citations"]:
            if isinstance(citation, dict) and "extrait" not in citation:
                for cle_erronee in ("extrait:", "extrait="):
                    if cle_erronee in citation:
                        citation["extrait"] = citation.pop(cle_erronee)
                        break
    return schema.model_validate(donnees)


def ask_structured(llm: LLMClient, schema: type[T], system: str, user: str, *, essais: int = 2) -> T:
    """Renvoie une instance validée de `schema`, ou lève la dernière erreur après `essais` tentatives."""
    system_complet = system + "\n\n" + CONSIGNE_FORMAT.format(
        schema=json.dumps(schema.model_json_schema(), ensure_ascii=False)
    )
    message = user
    derniere_erreur: Exception | None = None
    for _ in range(essais):
        brut = llm.chat(system_complet, message, json_mode=True)
        try:
            return _valider_json(schema, brut)
        except (ValidationError, ValueError) as err:
            derniere_erreur = err
            if '"properties"' in brut or '"$defs"' in brut:
                correction = (
                    "Tu as renvoyé la définition du JSON Schema, pas une réponse remplie. "
                    "Réponds à la question d'origine avec les valeurs attendues ; ne recopie "
                    "pas la définition ni les descriptions des champs."
                )
            else:
                correction = (
                    "La validation a échoué. Les contraintes du schéma et l'erreur ci-dessous "
                    "priment sur toute valeur demandée dans la question : remplace les valeurs "
                    "hors limites par des valeurs autorisées, corrige les champs manquants et "
                    "renvoie un objet complet. Pour chaque citation, les clés doivent être "
                    "exactement source, section et extrait, sans ponctuation dans les noms. "
                    f"Erreur de validation : {err}"
                )
            message = f"{user}\n\n{correction}\nRenvoie uniquement le JSON corrigé."
    assert derniere_erreur is not None
    raise derniere_erreur
