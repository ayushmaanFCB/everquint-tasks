# BillSum Search and Summarization Report

## Corpus and preparation

- The [BillSum U.S. test split](https://huggingface.co/datasets/FiscalNote/billsum) provides bill text, titles, and reference summaries. The local index contains **3,269 bills** and **16,149 passages**.
- The downloader caches the raw records so a rebuild can reuse them. It normalizes whitespace and splits bills into 320-word passages with 40 words of overlap to retain context at the boundaries.
- Each passage keeps its bill title and dataset row ID. Reference summaries are reserved for evaluation.

## System design

| Stage | Implementation | Reason |
| --- | --- | --- |
| Keyword retrieval | SQLite FTS5 with BM25 and extra weight for title matches | Finds distinctive words and phrases efficiently |
| Semantic retrieval | Local `minishlab/potion-base-8M` vectors ranked by dot product | Finds relevant passages whose wording differs from the query |
| Rank fusion | Keep the best passage per bill in each list and add `1 / (60 + rank)` per list | Combines rankings and returns each bill once |
| Summarization | Send the query and excerpts to `openai/gpt-oss-20b` through Groq Chat Completions | Produces a query-focused summary with bill ID citations and a requested length |
| Interface | The CLI and Gradio share the same retrieval and summary functions | Pagination reuses the results already stored in the Gradio session |

## Evaluation

- The test set contains 12 queries in `queries.json`, one for each of the first 12 BillSum rows. Each query searches the full corpus and has one labeled target bill.
- **Recall@k** measures how often the target appears in the first `k` results. **MRR@5** averages the reciprocal rank of the target and assigns zero to a miss.
- The full evaluation compares the three retrieval methods and measures ROUGE-1 and ROUGE-2 F1 against the BillSum references. It records search and summarization latency separately.

| Method | Recall@1 | Recall@5 | MRR@5 |
| --- | ---: | ---: | ---: |
| BM25 | 58.3% | 83.3% | 0.688 |
| Embeddings | 25.0% | 41.7% | 0.299 |
| Hybrid | 41.7% | 83.3% | 0.558 |

- BM25 found **10 of 12** target bills in its first five results. Mean search time was **84 ms** in the latest saved keyword evaluation.
- Hybrid matched BM25 on Recall@5 and placed fewer targets first. The retrieval-only run took **305 ms per query** on average to produce all three rankings, including the initial local model load.
- The grazing-fee query returned its target at rank 1, and the offshore revenue-sharing query returned its target at rank 2. The Mississippi River monitoring and student financial literacy queries missed the top five.
- The full Groq run saved 12 summaries and their excerpts in `results/evaluation.json`.

| Summary metric | 12-query mean |
| --- | ---: |
| ROUGE-1 F1 | 0.362 |
| ROUGE-2 F1 | 0.140 |
| Search time during the full run | 0.273 s |
| Summary time | 18.33 s |

## Summary review

The scores in `results/human-review.csv` compare all 12 summaries with their saved excerpts.

| Criterion | 0 | 1 | 2 |
| --- | --- | --- | --- |
| Groundedness | A material claim lacks support | Minor factual or citation error | Claims and citations match the excerpts |
| Coverage | Misses the main provisions | Covers some relevant provisions | Covers the main provisions relevant to the query |
| Clarity | Hard to follow | Mostly clear | Clear and within the requested length |

- Average scores out of 2 were **1.00 groundedness**, **1.17 coverage**, and **1.50 clarity**.
- The public safety benefits summary missed scholarship evidence in a retrieved excerpt. The offshore revenue answer combined provisions from distinct bills. The student financial literacy answer correctly flagged insufficient evidence after retrieval missed the target bill.

## Challenges and limitations

- Groq handles text generation. Local embeddings keep indexing and hybrid retrieval available without a Groq key.
- Several passages can match from the same bill. Keeping the best passage per bill in each ranking leaves room for other results.
- A single target per query can undercount relevant bills. The 12-query sample provides a small baseline.
- ROUGE measures word overlap. A correct paraphrase or a focused answer can score lower against a reference that summarizes the entire bill.
- Semantic retrieval scans all stored vectors. An approximate nearest-neighbor index would reduce lookup work as the corpus grows.
