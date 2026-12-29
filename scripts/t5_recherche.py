"""T5 : retrouver les passages les plus proches d'une question dans l'index."""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rag.retrieve import Retriever  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Recherche sémantique dans le corpus TP7.")
    parser.add_argument("question", help="Question à rechercher (mettre entre guillemets)")
    parser.add_argument("tp", nargs="?", help="Filtre facultatif, par exemple TP7")
    args = parser.parse_args()

    retriever = Retriever()
    for hit in retriever.search(args.question, k=4, tp=args.tp):
        print(f"{hit.score:.2f}  {hit.tp:6s} {hit.source} § {hit.section}")


if __name__ == "__main__":
    main()