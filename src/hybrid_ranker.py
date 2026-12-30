"""Compatibility CLI for the supported candidate matching pipeline."""

from src.final_ranker import rank_candidates


def main():
    query = input("Paste a job description: ").strip()
    for rank, candidate in enumerate(rank_candidates(query), start=1):
        print(f"{rank}. {candidate['name']} | match signal {candidate['final']:.3f}")
        print(f"   {candidate['reason']}")


if __name__ == "__main__":
    main()
