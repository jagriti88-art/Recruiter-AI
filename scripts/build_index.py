"""Generate or refresh local model and FAISS artifacts."""

import argparse

from src.final_ranker import create_ranker


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="Recompute embeddings even when artifacts match.")
    args = parser.parse_args()
    ranker = create_ranker(force_rebuild=args.force)
    print(f"Ready: {len(ranker.candidates)} fictional profiles indexed.")


if __name__ == "__main__":
    main()
