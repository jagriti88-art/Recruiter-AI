"""Export synthetic local matches for a supplied job description."""
import argparse
import csv
from pathlib import Path
from docx import Document
from src.final_ranker import rank_candidates


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jd", required=True, help="Path to a TXT or DOCX job description")
    parser.add_argument("--out", default="candidate_matches.csv")
    parser.add_argument("--limit", type=int, default=100)
    args = parser.parse_args()
    path = Path(args.jd)
    if path.suffix.lower() == ".docx":
        doc = Document(path)
        query = "\n".join(p.text for p in doc.paragraphs)
    elif path.suffix.lower() == ".txt":
        query = path.read_text(encoding="utf-8")
    else:
        parser.error("Use a TXT or DOCX file")
    results = rank_candidates(query, args.limit)
    with open(args.out, "w", encoding="utf-8", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["candidate_id", "rank", "score", "reasoning"])
        for i, row in enumerate(results, 1):
            writer.writerow([row["candidate_id"], i, row["final"], row["reason"]])
    print(f"Exported {len(results)} synthetic profiles to {args.out}")


if __name__ == "__main__":
    main()
