"""Lazy search entry point for callers that do not use the Streamlit UI."""

from src.final_ranker import rank_candidates


def search_candidates(query: str, top_k: int = 10):
    return rank_candidates(query, top_k)
