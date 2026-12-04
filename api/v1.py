from fastapi import APIRouter, Depends, HTTPException

from api.model import load_model
from api.schemas import PredictRequest, PredictResponse
from api.securite import verifier_cle

router = APIRouter(prefix="/v1", dependencies=[Depends(verifier_cle)])

@router.get("/health")
def health():
    return {"status": "OK", "model": load_model().model_name}

@router.post("/predict", response_model=PredictResponse)
def predict_v1(request: PredictRequest):
    try:
        clf = load_model()
        result = clf.predict(request.text)
        return result
    except Exception:
        raise HTTPException(
            status_code=500,
            detail={"erreur": {"code": "ERREUR_INTERNE", "message": "Erreur du modèle"}},
        ) from None