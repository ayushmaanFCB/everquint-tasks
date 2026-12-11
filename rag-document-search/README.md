# Congressional Bills Search and Summarization

Search U.S. congressional bills and generate a summary with citations to the retrieved excerpts. The project includes a CLI, an evaluation script, and a local Gradio demo.

> **Fresh checkout:** After installing the dependencies, run `python rag.py index` once before starting Gradio. Search reuses the saved index on later runs.

## Dataset

- The corpus comes from the U.S. test split of [BillSum on Hugging Face](https://huggingface.co/datasets/FiscalNote/billsum). It contains 3,269 bills with titles, full text, and reference summaries.
- The first index build downloads the records into `data/bills.jsonl`. Search uses the titles and bill text, while evaluation uses the reference summaries.

## Tech stack

| Component | Technology |
| --- | --- |
| Runtime | Python 3.12+ |
| Storage and keyword search | SQLite with FTS5 and BM25 |
| Embeddings | Model2Vec with `minishlab/potion-base-8M` on CPU |
| Ranking | Exact vector similarity and reciprocal rank fusion |
| Summarization | Groq Python SDK with `openai/gpt-oss-20b` |
| Interface | Python CLI and Gradio |

## How it works

```mermaid
flowchart LR
    A[BillSum bills] --> B[Clean text and split into passages]
    B --> C[SQLite BM25 index]
    B --> D[Stored passage embeddings]
    E[User query] --> F[Run keyword and embedding search]
    C --> F
    D --> F
    F --> G[Fuse rankings and select excerpts]
    G --> H[Generate a cited summary]
```

## Setup

Run these commands from the `rag-document-search` folder in PowerShell. Use a Python installation with SQLite FTS5 enabled.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

On first setup, copy the configuration template and fill in `GROQ_API_KEY` in `.env`. If you already have a `.env` file, add the Groq setting to it. The file is ignored by Git.

```powershell
Copy-Item .env.example .env
```

## Run the pipeline

The index build downloads the local embedding model on first use and caches it under `data/hf-cache/` by default. Rebuild once if you have an older index. Indexing and retrieval run without a Groq key.

```powershell
.\.venv\Scripts\python.exe rag.py index
.\.venv\Scripts\python.exe rag.py search "How would coastal states share offshore leasing revenue?" --top 5 --length short
.\.venv\Scripts\python.exe evaluate.py
```

- Summary lengths are `short`, `medium`, and `long`.
- Add `--keywords-only` to the commands to run the BM25 workflow without a key. Use the keyword-only index setup if starting from scratch.
- Run `evaluate.py --retrieval-only` to compare all three retrieval methods without a Groq key.
- Rebuild the index after changing `EMBEDDING_MODEL`. Change `GROQ_SUMMARY_MODEL` independently.
- The full evaluation writes `results/evaluation.json` and `results/human-review-template.csv`. Keyword and retrieval-only runs also save their results in `results/`.
- See the [report](REPORT.md) for measured scores and the review rubric.

## Gradio demo

```powershell
.\.venv\Scripts\python.exe app.py
```

Open the local URL shown in the terminal. Enter a query or choose a suggestion, select a summary length, and click **Search**. The interface shows three excerpts per page. Select **Keyword search only** when using a keyword-only index.

## Submission files

| Include | Purpose |
| --- | --- |
| Python source, `requirements.txt`, and `.env.example` | Run the CLI, evaluator, and Gradio app |
| `README.md`, `REPORT.md`, and `queries.json` | Setup, methodology, and evaluation inputs |
| `results/evaluation*.json` | Retrieval scores, generated summaries, and source excerpts |
| `results/human-review*.csv` | Review template and completed rubric rows |

Git ignores local credentials (`.env` and variants), `.venv/`, Python cache files, and `data/`. The index command rebuilds the data directory from the public corpus and embedding model.
