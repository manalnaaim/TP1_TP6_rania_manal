"""Génération : prompt avec contexte délimité, réponse JSON validée, citations vérifiées."""
from __future__ import annotations

import os

from llm.client import LLMClient
from rag.prompts import SYSTEM_RAG
from rag.retrieve import Hit, Retriever
from rag.schemas import Citation, RagAnswer
from rag.structured import ask_structured

SEUIL_PERTINENCE = float(os.getenv("RAG_SEUIL", "0.60"))   # garde-fou grossier : en dessous, abstention sans appel LLM
MARGE_PASSAGES_PROCHES = 0.01


def formater_contexte(hits: list[Hit]) -> str:
    """Chaque passage est numéroté et délimité ; la source est donnée pour la citation."""
    blocs = []
    for i, h in enumerate(hits, 1):
        blocs.append(f'<passage n="{i}" source="{h.source}" section="{h.section}">\n{h.texte}\n</passage>')
    return "<contexte>\n" + "\n".join(blocs) + "\n</contexte>"


def selectionner_passages(hits: list[Hit]) -> list[Hit]:
    """Limite les distracteurs, mais conserve un 3e passage si son score est quasi ex aequo."""
    if len(hits) < 3:
        return hits
    if hits[1].score - hits[2].score <= MARGE_PASSAGES_PROCHES:
        return hits[:3]
    return hits[:2]


def verifier_citations(reponse: RagAnswer, hits: list[Hit]) -> tuple[RagAnswer, list[Citation]]:
    """Garde les citations dont l'extrait figure vraiment dans un passage fourni."""
    def normaliser_avec_positions(texte: str) -> tuple[str, list[int]]:
        caracteres, positions = [], []
        for index, caractere in enumerate(texte):
            for normalise in caractere.casefold():
                if normalise.isalnum():
                    caracteres.append(normalise)
                    positions.append(index)
                elif caracteres and caracteres[-1] != " ":
                    caracteres.append(" ")
                    positions.append(index)
        debut = 0
        fin = len(caracteres)
        while debut < fin and caracteres[debut] == " ":
            debut += 1
        while fin > debut and caracteres[fin - 1] == " ":
            fin -= 1
        return "".join(caracteres[debut:fin]), positions[debut:fin]

    passages = [(h, *normaliser_avec_positions(h.texte)) for h in hits]
    valides, rejetees = [], []
    for c in reponse.citations:
        extrait_normalise, _ = normaliser_avec_positions(c.extrait)
        correspondance = None
        if extrait_normalise:
            for hit, texte_normalise, positions in passages:
                debut = texte_normalise.find(extrait_normalise)
                if debut >= 0:
                    fin = debut + len(extrait_normalise) - 1
                    extrait_exact = hit.texte[positions[debut]:positions[fin] + 1]
                    correspondance = c.model_copy(update={
                        "source": hit.source,
                        "section": hit.section,
                        "extrait": extrait_exact,
                    })
                    break
        if correspondance is not None:
            valides.append(correspondance)
        else:
            rejetees.append(c)
    if not valides and not reponse.hors_corpus:
        # Aucune citation vérifiable : on dégrade en abstention plutôt que de livrer une réponse non fondée.
        reponse = RagAnswer(
            reponse="Je ne peux pas étayer de réponse à partir du cours : " + reponse.reponse,
            citations=[], confiance=min(reponse.confiance, 0.3), hors_corpus=True,
        )
    else:
        reponse = reponse.model_copy(update={"citations": valides})
    return reponse, rejetees


class RagPipeline:
    def __init__(self, llm: LLMClient | None = None, retriever: Retriever | None = None) -> None:
        self.llm = llm or LLMClient()
        self.retriever = retriever or Retriever()

    def ask(self, question: str, k: int = 4, tp: str | None = None) -> dict:
        hits = self.retriever.search(question, k=k, tp=tp)
        if not hits or hits[0].score < SEUIL_PERTINENCE:
            reponse = RagAnswer(
                reponse="Le cours ne semble pas traiter cette question.",
                citations=[], confiance=0.0, hors_corpus=True,
            )
            return {"answer": reponse.model_dump(), "hits": [h.__dict__ for h in hits], "citations_rejetees": 0, "llm_appele": False}

        contexte_hits = selectionner_passages(hits)
        user = formater_contexte(contexte_hits) + f"\n\nQuestion : {question}"
        try:
            brute = ask_structured(self.llm, RagAnswer, SYSTEM_RAG, user)
        except Exception as err:                      # JSON invalide deux fois, délai, serveur absent
            brute = RagAnswer(reponse=f"Réponse indisponible ({type(err).__name__}).",
                              citations=[], confiance=0.0, hors_corpus=True)
        reponse, rejetees = verifier_citations(brute, contexte_hits)
        return {
            "answer": reponse.model_dump(),
            "hits": [h.__dict__ for h in hits],
            "citations_rejetees": len(rejetees),
            "llm_appele": True,
            "latence_s": round(self.llm.last_latency_s, 2),
        }
