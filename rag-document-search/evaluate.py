import argparse
from collections import Counter
from contextlib import closing
import csv
import json
import re
import sqlite3
from statistics import mean
from time import perf_counter

from config import ROOT, load_env
from rag import excerpts, keyword_matches, open_index, rankings, summarize


TOP = 5
RESULTS = ROOT / "results"


def rouge(summary, reference, size):
    def grams(text):
        text = re.sub(r"\[\d+\]", "", text.casefold())
        words = re.findall(r"\w+", text)
        return Counter(tuple(words[i:i + size]) for i in range(len(words) - size + 1))

    actual = grams(summary)
    expected = grams(reference)
    total = actual.total() + expected.total()
    return 2 * (actual & expected).total() / total if total else 0.0


def evaluate(keywords_only, retrieval_only=False):
    queries = json.loads((ROOT / "queries.json").read_text(encoding="utf-8"))
    with_summaries = not (keywords_only or retrieval_only)
    rows = []
    with closing(open_index()) as db:
        for target, query in queries.items():
            target = int(target)
            reference = db.execute("SELECT reference FROM documents WHERE id = ?",
                                   (target,)).fetchone()
            if reference is None:
                raise ValueError(f"Bill {target} is missing from the index.")
            start = perf_counter()
            methods = ({"bm25": keyword_matches(db, query, TOP)} if keywords_only
                       else rankings(db, query, TOP))
            positions = {}
            for method, matches in methods.items():
                positions[method] = next((i for i, doc_id in enumerate(matches, 1)
                                          if doc_id == target), None)
            row = {"target": target, "query": query, "ranks": positions,
                   "search_seconds": perf_counter() - start}

            if with_summaries:
                sources = excerpts(db, methods["hybrid"])
                start = perf_counter()
                summary = summarize(query, sources, "medium")
                row.update({
                    "summary_seconds": perf_counter() - start,
                    "summary": summary,
                    "reference": reference[0],
                    "sources": sources,
                    "rouge_1": rouge(summary, reference[0], 1),
                    "rouge_2": rouge(summary, reference[0], 2),
                })
            rows.append(row)

    scores = {}
    for method in rows[0]["ranks"]:
        ranks = [row["ranks"][method] for row in rows]
        scores[method] = {
            "recall@1": mean(rank == 1 for rank in ranks),
            "recall@5": mean(rank is not None for rank in ranks),
            "mrr@5": mean(1 / rank if rank else 0 for rank in ranks),
        }
    scores["mean_search_seconds"] = mean(row["search_seconds"] for row in rows)
    RESULTS.mkdir(exist_ok=True)
    if with_summaries:
        for field in ("rouge_1", "rouge_2", "summary_seconds"):
            scores[f"mean_{field}"] = mean(row[field] for row in rows)
        with (RESULTS / "human-review-template.csv").open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(["bill_id", "groundedness", "coverage", "clarity", "notes"])
            writer.writerows((row["target"], "", "", "", "") for row in rows)

    if keywords_only:
        name = "evaluation-keywords.json"
    elif retrieval_only:
        name = "evaluation-retrieval.json"
    else:
        name = "evaluation.json"
    (RESULTS / name).write_text(json.dumps({"scores": scores, "queries": rows}, indent=2) + "\n",
                                encoding="utf-8")
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Measure retrieval and summary quality.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--keywords-only", action="store_true")
    mode.add_argument("--retrieval-only", action="store_true")
    args = parser.parse_args()
    try:
        load_env()
        evaluate(args.keywords_only, args.retrieval_only)
    except (ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"{exc}\n")
