"""Compatibility command for rebuilding the local synthetic candidate index."""

from src.final_ranker import create_ranker


def main():
    ranker = create_ranker(force_rebuild=True)
    print(f"Indexed {len(ranker.candidates)} fictional profiles.")


if __name__ == "__main__":
    main()
