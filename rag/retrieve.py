"""Recherche des passages les plus proches d'une question."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from chromadb.api.types import Where

from rag.index import Embedder, get_collection
from rag.sources import sources_approuvees


@dataclass
class Hit:
    texte: str
    source: str
    section: str
    tp: str
    score: float          # similarité cosinus, 1 = identique


class Retriever:
    def __init__(
        self,
        emb: Embedder | None = None,
        col=None,
        sources: frozenset[str] | None = None,
    ) -> None:
        self.sources = sources if sources is not None else sources_approuvees()
        self.emb = emb or Embedder()
        self.col = col if col is not None else get_collection()

    def search(self, question: str, k: int = 4, tp: str | None = None) -> list[Hit]:
        approved_source_condition: dict[Literal["$in", "$nin"], list[str | int | float | bool]] = {
            "$in": sorted(self.sources),
        }
        source_filter: Where = {"source": approved_source_condition}
        where = source_filter
        if tp:
            tp_filter: Where = {"tp": tp}
            where = {"$and": [source_filter, tp_filter]}
        res = self.col.query(
            query_embeddings=self.emb.encode([question]),
            n_results=k,
            where=where,
            include=["documents", "metadatas", "distances"],
        )
        documents, metadatas, distances = res["documents"], res["metadatas"], res["distances"]
        if documents is None or metadatas is None or distances is None:
            raise RuntimeError("ChromaDB n'a pas renvoyé les champs demandés pour la recherche.")
        if not documents or not metadatas or not distances:
            return []
        hits = []
        for doc, meta, dist in zip(
            documents[0], metadatas[0], distances[0], strict=True
        ):
            source, section, tp_value = meta.get("source"), meta.get("section"), meta.get("tp")
            if not all(isinstance(value, str) for value in (source, section, tp_value)):
                raise ValueError(f"Métadonnées de passage incomplètes ou invalides : {meta}")
            hits.append(Hit(doc, source, section, tp_value, score=1.0 - dist))
        return hits
