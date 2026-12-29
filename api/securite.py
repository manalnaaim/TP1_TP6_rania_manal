import os

from dotenv import load_dotenv
from fastapi import Header, HTTPException

load_dotenv()


def _lire_cles():
    brut = os.environ.get("API_KEYS", "")
    if not brut:
        return {"cle-client", "cle-service-secret"}
    cles = set()
    for morceau in brut.split(","):
        cles.add(morceau.split(":")[0].strip())
    return cles

CLES_AUTORISEES = _lire_cles()

def verifier_cle(x_api_key: str = Header(default="")):
    if not x_api_key or x_api_key not in CLES_AUTORISEES:
        raise HTTPException(
            status_code=401,
            detail={"erreur": {"code": "NON_AUTHENTIFIE", "message": "Clé invalide"}}
        )
