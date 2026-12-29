"""API REST du classifier de sentiment."""
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.model import load_model
from api.rag_router import router as rag_router
from api.schemas import HealthResponse, PredictRequest, PredictResponse
from api.v1 import router as v1_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("sentiment_api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Démarrage de l'API...")
    app.state.classifier = load_model()
    rag_enabled = os.getenv("RAG_ENABLED", "false").strip().lower() in {"1", "true", "yes", "on"}
    if rag_enabled:
        from rag.generate import RagPipeline

        app.state.rag = RagPipeline()
    else:
        app.state.rag = None
        logger.info("RAG désactivé (RAG_ENABLED=false)")
    yield
    logger.info("Arrêt de l'API")


app = FastAPI(title="Sentiment Analysis API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(v1_router)
app.include_router(rag_router)


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    if isinstance(exc.detail, dict) and "erreur" in exc.detail:
        return JSONResponse(status_code=exc.status_code, content=exc.detail)
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    erreurs_propres = []
    for err in exc.errors():
        erreurs_propres.append({
            "type": err.get("type", ""),
            "loc": list(err.get("loc", [])),
            "msg": str(err.get("msg", "")),
            "input": str(err.get("input", "")),
        })
    return JSONResponse(
        status_code=422,
        content={
            "detail": erreurs_propres,
            "erreur": {"code": "ENTREE_INVALIDE", "message": "Texte invalide"},
        },
    )


def _classifier():
    clf = getattr(app.state, "classifier", None)
    if clf is None:
        raise HTTPException(
            status_code=503,
            detail={"erreur": {"code": "MODELE_INDISPONIBLE", "message": "Modèle non chargé"}},
        )
    return clf


@app.get("/")
async def root():
    return {"message": "Sentiment Analysis API", "docs": "/docs", "health": "/health"}


@app.get("/health", response_model=HealthResponse)
async def health_check():
    return {"status": "OK", "model": _classifier().model_name}


@app.post("/predict", response_model=PredictResponse)
async def predict(request: PredictRequest):
    clf = _classifier()
    try:
        result = clf.predict(request.text)
    except Exception:
        logger.exception("Erreur lors de la prédiction")
        raise HTTPException(
            status_code=500,
            detail={"erreur": {"code": "ERREUR_INTERNE", "message": "Erreur du serveur"}},
        ) from None
    return result
