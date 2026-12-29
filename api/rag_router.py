"""Routes /v1/rag : poser une question, réingérer, consulter l'état de l'index."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

router = APIRouter(prefix="/v1/rag", tags=["rag"])


class CitationResponse(BaseModel):
    source: str
    section: str = ""
    extrait: str


class RagAnswerResponse(BaseModel):
    reponse: str
    citations: list[CitationResponse]
    confiance: float = Field(ge=0.0, le=1.0)
    hors_corpus: bool


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=500)
    k: int = Field(default=4, ge=1, le=10)
    tp: str | None = Field(default=None, pattern=r"^TP\d+$")


class AskResponse(BaseModel):
    answer: RagAnswerResponse
    sources: list[dict]
    llm_appele: bool
    citations_rejetees: int = 0
    latence_s: float | None = None


def _pipeline(request: Request) -> Any:
    rag = getattr(request.app.state, "rag", None)
    if rag is None:
        raise HTTPException(
            status_code=503,
            detail="RAG désactivé ; activez RAG_ENABLED et configurez le modèle d'embedding.",
        )
    return rag


@router.post("/ask", response_model=AskResponse)
def ask(req: AskRequest, request: Request) -> AskResponse:
    r = _pipeline(request).ask(req.question, k=req.k, tp=req.tp)
    sources = [{"source": h["source"], "section": h["section"], "score": round(h["score"], 2)} for h in r["hits"]]
    return AskResponse(answer=r["answer"], sources=sources, llm_appele=r["llm_appele"], citations_rejetees=r.get("citations_rejetees", 0), latence_s=r.get("latence_s"))


@router.post("/ingest")
def ingest(request: Request) -> dict:
    from rag.ingest import UnapprovedSourcesError, ingerer
    rag = _pipeline(request)
    try:
        bilan = ingerer(col=rag.retriever.col, emb=rag.retriever.emb)
    except UnapprovedSourcesError as err:
        raise HTTPException(status_code=409, detail=str(err)) from err
    return {"fichiers": bilan, "total": rag.retriever.col.count()}


@router.get("/stats")
def stats(request: Request) -> dict:
    rag = _pipeline(request)
    col = rag.retriever.col
    return {"collection": col.name, "chunks": col.count(), "modele_llm": rag.llm.config.model,
            "local": rag.llm.config.is_local}
