"""Compatibility command for generating synthetic candidate embeddings."""

from src.final_ranker import create_ranker


def main():
    ranker = create_ranker(force_rebuild=True)
    print(f"Generated embeddings for {len(ranker.candidates)} fictional profiles.")


if __name__ == "__main__":
    main()
