"""Vérifie la pile Docker Compose du TP6 avant sa livraison."""
import argparse
import json
import subprocess
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def compose(*arguments: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["docker", "compose", *arguments],
        check=check,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def port(service: str, target: int) -> int:
    sortie = compose("port", service, str(target)).stdout.strip().splitlines()
    if not sortie:
        raise RuntimeError(f"Compose n'a pas publié le port {target} du service {service}.")
    return int(sortie[0].rsplit(":", 1)[1])


def reponse_http(url: str, *, data: bytes | None = None) -> tuple[int, bytes]:
    requete = Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urlopen(requete, timeout=5) as reponse:
            return reponse.status, reponse.read()
    except HTTPError as erreur:
        return erreur.code, erreur.read()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep", action="store_true", help="laisser les services démarrés")
    parser.add_argument("--no-build", action="store_true", help="réutiliser les images existantes")
    args = parser.parse_args()

    commande = ["up", "-d", "--wait", "--wait-timeout", "180"]
    if not args.no_build:
        commande.append("--build")

    try:
        lancement = compose(*commande, check=False)
    except FileNotFoundError:
        print("ÉCHEC : Docker Compose est introuvable. Installez ou démarrez Docker Desktop.")
        return 1
    if lancement.returncode:
        print("ÉCHEC : docker compose up n'a pas démarré la pile.")
        print(lancement.stdout)
        print(lancement.stderr)
        return 1

    validations = 0
    reussies = 0

    def verifier(nom: str, resultat: bool, detail: str = "") -> None:
        nonlocal validations, reussies
        validations += 1
        reussies += int(resultat)
        print(f"{'OK' if resultat else 'ÉCHEC'} {validations}/9 : {nom}")
        if detail and not resultat:
            print(f"  {detail}")

    verifier("Compose a démarré API et interface", True)

    try:
        api_port = port("api", 8000)
        ui_port = port("ui", 8501)
        api_url = f"http://127.0.0.1:{api_port}"
        try:
            code, corps = reponse_http(f"{api_url}/health")
            health = json.loads(corps)
            verifier("GET /health répond", code == 200, f"HTTP {code}: {corps!r}")
            verifier(
                "le modèle est chargé",
                code == 200 and health.get("status") == "OK" and bool(health.get("model")),
                f"Réponse: {health}",
            )
        except (URLError, json.JSONDecodeError, RuntimeError) as erreur:
            verifier("GET /health répond", False, str(erreur))
            verifier("le modèle est chargé", False, str(erreur))

        for nom, texte, etiquette_interdite in (
            ("avis positif", "Livraison rapide, produit conforme, très satisfait", "NEGATIVE"),
            ("avis négatif", "Produit cassé et service injoignable, à fuir", "POSITIVE"),
        ):
            try:
                code, corps = reponse_http(
                    f"{api_url}/predict",
                    data=json.dumps({"text": texte}).encode("utf-8"),
                )
                resultat = json.loads(corps)
                valide = (
                    code == 200
                    and resultat.get("label") in {"POSITIVE", "NEGATIVE", "INDETERMINE"}
                    and resultat.get("label") != etiquette_interdite
                    and isinstance(resultat.get("score"), (float, int))
                )
                verifier(nom, valide, f"HTTP {code}: {resultat}")
            except (URLError, json.JSONDecodeError) as erreur:
                verifier(nom, False, str(erreur))

        try:
            code, _ = reponse_http(
                f"{api_url}/predict",
                data=json.dumps({"text": ""}).encode("utf-8"),
            )
            verifier("un texte vide est refusé (422)", code == 422, f"HTTP {code}")
        except URLError as erreur:
            verifier("un texte vide est refusé (422)", False, str(erreur))

        try:
            code, _ = reponse_http(f"http://127.0.0.1:{ui_port}/")
            verifier("l'interface Streamlit répond", code == 200, f"HTTP {code}")
        except URLError as erreur:
            verifier("l'interface Streamlit répond", False, str(erreur))

        utilisateur = compose("exec", "-T", "api", "id", "-u", check=False)
        verifier(
            "l'API ne tourne pas en root",
            utilisateur.returncode == 0 and utilisateur.stdout.strip() == "10001",
            utilisateur.stderr.strip(),
        )

        env_absent = compose(
            "exec", "-T", "api", "test", "!", "-e", "/app/.env", check=False
        )
        verifier(
            ".env n'est pas présent dans le conteneur",
            env_absent.returncode == 0,
            env_absent.stderr.strip(),
        )
    except (subprocess.CalledProcessError, RuntimeError, ValueError) as erreur:
        print(f"ÉCHEC : vérification Compose impossible : {erreur}")
        return 1
    finally:
        if not args.keep:
            arret = compose("down", check=False)
            if arret.returncode:
                print("AVERTISSEMENT : docker compose down a échoué.")
                print(arret.stderr)

    print(f"Résultat : {reussies}/{validations} vérifications réussies")
    return 0 if reussies == validations == 9 else 1


if __name__ == "__main__":
    sys.exit(main())
