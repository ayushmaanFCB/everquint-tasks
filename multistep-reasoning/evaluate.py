import argparse
import json
import re

from agent import ROOT, ProviderError, groq_provider, load_env, solve
from prompts import EXECUTOR, PLANNER, VERIFIER


def fixture_provider(case):
    def ask(prompt, payload):
        if prompt == PLANNER:
            response = {"steps": ["Identify the quantities and constraints", "Calculate and check the requested result"]}
        elif prompt == EXECUTOR:
            response = {"answer": case["answer"], "explanation": case["explanation"],
                        "facts": [case["explanation"]]}
        elif prompt == VERIFIER:
            passed = bool(case["answer"])
            response = {"checks": [
                {"check_name": "answer", "passed": passed, "details": case["explanation"]},
                {"check_name": "constraints", "passed": passed,
                 "details": "The supplied quantities and units agree." if passed else "A required quantity is missing."},
            ]}
        else:
            raise AssertionError("Unexpected prompt")
        return json.dumps(response)
    return ask


def run_cases(provider=None):
    cases = json.loads((ROOT / "tests" / "cases.json").read_text(encoding="utf-8"))
    rows = []
    for case in cases:
        ask = provider if provider is not None else fixture_provider(case)
        output = solve(case["question"], ask)
        checks = output["metadata"]["checks"]
        check_names = {check["check_name"] for check in checks}
        verified = {"answer", "constraints"} <= check_names and all(check["passed"] for check in checks)
        expected_status = "success" if case["answer"] else "failed"
        unexpected_error = not {"answer", "constraints"} <= check_names
        matched = re.fullmatch(case["pattern"], output["answer"].rstrip("."),
                               flags=re.IGNORECASE) is not None
        passed = matched and output["status"] == expected_status and not unexpected_error
        rows.append({
            "id": case["id"], "difficulty": case["difficulty"],
            "question": case["question"], "expected_answer": case["answer"],
            "expected_status": expected_status, "output": output,
            "verifier_passed": verified, "retried": output["metadata"]["retries"] > 0,
            "passed": passed, "provider": "groq" if provider is not None else "fixture",
        })
        mark = "PASS" if passed else "FAIL"
        print(f"{mark} {case['id']} (retries: {output['metadata']['retries']})", flush=True)
    return rows


def write_logs(rows, destination):
    with destination.open("w", encoding="utf-8") as file:
        for row in rows:
            file.write(json.dumps(row, ensure_ascii=False) + "\n")


def main():
    parser = argparse.ArgumentParser(description="Run the reasoning assignment evaluation.")
    parser.add_argument("--offline", action="store_true", help="use fixed fixtures in place of Groq")
    args = parser.parse_args()
    load_env()
    try:
        rows = run_cases(None if args.offline else groq_provider())
    except ProviderError as exc:
        parser.exit(1, f"{exc}\n")
    folder = ROOT / "results"
    folder.mkdir(exist_ok=True)
    mode = "offline" if args.offline else "groq"
    write_logs(rows, folder / f"evaluation-{mode}.jsonl")
    examples = [*rows[:4], *(row for row in rows if row["difficulty"] == "tricky")]
    write_logs(examples, folder / f"example-runs-{mode}.jsonl")
    passed = sum(row["passed"] for row in rows)
    print(f"{passed}/{len(rows)} cases passed ({mode}). Logs saved in results/.")
    return 0 if passed == len(rows) else 1


if __name__ == "__main__":
    raise SystemExit(main())
