# Multistep Reasoning Agent

A CLI for short arithmetic, time, and constraint problems. The agent returns a final answer, a brief explanation, and verification metadata in JSON.

## Tech stack

| Component | Technology |
| --- | --- |
| Runtime and CLI | Python and `argparse` |
| Model provider | Groq Python SDK with `openai/gpt-oss-20b` by default |
| Verification | Separate model call and Python checks for common time formats |
| Evaluation | JSONL logs and Python `unittest` |

## How it works

```mermaid
flowchart LR
    A[Word problem] --> B[Plan the approach]
    B --> C[Compute a candidate answer]
    C --> D[Verify against the original question]
    D -->|Pass| E[Return success JSON]
    D -->|Retry available| B
    D -->|Retry limit reached| F[Return failed JSON]
```

- The planner produces two to five short actions. The executor returns the answer, a brief explanation, and intermediate values for verification.
- The verifier recomputes the result from the original question and checks the candidate. Python also checks supported elapsed-time formats and exact-fit meeting slots.
- The agent retries planning and execution at most twice and passes the failure details into the next attempt. The final JSON includes the last plan, checks, and number of retries.

## Setup and run

From the `multistep-reasoning` folder, install the SDK and set `GROQ_API_KEY` in `.env`. You can reuse your Groq key from the RAG assignment.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
```

After adding the key, pass a question or run the script without arguments for a prompt.

```powershell
.\.venv\Scripts\python.exe agent.py "A train leaves at 14:30 and arrives at 18:05. How long is the journey?"
```

## Prompt design

The three prompts live in [prompts.py](prompts.py). Each phase has its own JSON contract so the agent can reject incomplete responses and pass only the relevant fields to the next stage.

| Phase | Output | Design choice |
| --- | --- | --- |
| Planner | Short action list | Calls out quantities, units, and constraints before solving |
| Executor | Answer, explanation, and facts | Keeps intermediate values available for verification |
| Verifier | Answer and constraint checks | Recomputes from the original question and returns specific feedback |

- The fallback is a failed status for a missing quantity or an answer the verifier cannot approve. An exactly fitting slot qualifies. A next-day rollover requires explicit wording or clear context.
- In tests, a verifier approval alone accepted an incorrect overnight duration or an omitted slot. The Python checks catch both cases for the supported formats.
- A future version could add programmatic checks for more arithmetic patterns and test a larger set of ambiguous questions.

## Evaluation

```powershell
.\.venv\Scripts\python.exe evaluate.py
.\.venv\Scripts\python.exe evaluate.py --offline
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

| Run | Result | Evidence |
| --- | ---: | --- |
| Groq | 11/11 cases passed | [Full evaluation](results/evaluation-groq.jsonl) and [8 example runs](results/example-runs-groq.jsonl) |
| Offline fixtures | 11/11 cases passed | [Fixture evaluation](results/evaluation-offline.jsonl) |
| Agent tests | 9/9 passed | Retry behavior, malformed responses, and local verification checks |

The suite has seven easy and four tricky questions. The missing-information case is expected to return `failed`. Each evaluation row records the question, final JSON, verifier outcome, and whether the agent retried.
