import argparse
import json
import os
from pathlib import Path
import re
import sys

from checks import time_check
from prompts import EXECUTOR, PLANNER, VERIFIER


ROOT = Path(__file__).resolve().parent
DEFAULT_MODEL = "openai/gpt-oss-20b"
MAX_RETRIES = 2


class PhaseError(ValueError):
    pass


class ProviderError(ValueError):
    pass


def load_env():
    path = ROOT / ".env"
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            name, separator, value = line.partition("=")
            if separator and name.strip() in {"GROQ_API_KEY", "GROQ_MODEL"}:
                os.environ.setdefault(name.strip(), value.strip().strip("\"'"))


def groq_provider(api_key=None, model=None):
    from groq import APIConnectionError, APIStatusError, Groq

    key = (api_key or os.getenv("GROQ_API_KEY", "")).strip()
    if not key:
        raise ProviderError("GROQ_API_KEY_MISSING: Set GROQ_API_KEY in .env.")
    model = model or os.getenv("GROQ_MODEL") or DEFAULT_MODEL
    client = Groq(api_key=key, base_url="https://api.groq.com", timeout=45.0)
    options = {"reasoning_effort": "low", "include_reasoning": False} if model.startswith(
        "openai/gpt-oss-"
    ) else {}

    def ask(prompt, payload):
        try:
            completion = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": prompt},
                    {"role": "user", "content": json.dumps(payload, ensure_ascii=False)},
                ],
                response_format={"type": "json_object"},
                temperature=0,
                max_completion_tokens=1200,
                **options,
            )
        except APIStatusError as exc:
            body = exc.body if isinstance(exc.body, dict) else {}
            error = body.get("error", body)
            code = error.get("code") if isinstance(error, dict) else None
            suffix = (f" ({code})" if isinstance(code, str) and
                      re.fullmatch(r"[a-zA-Z0-9_]{1,64}", code) else "")
            if code == "json_validate_failed":
                raise PhaseError("Groq could not produce valid JSON.") from exc
            raise ProviderError(f"Groq returned HTTP {exc.status_code}{suffix}.") from exc
        except APIConnectionError as exc:
            raise ProviderError("Could not connect to Groq.") from exc
        if not completion.choices or completion.choices[0].finish_reason == "length":
            raise PhaseError("Groq returned an incomplete response.")
        return completion.choices[0].message.content or ""

    return ask


def read_object(ask, prompt, payload):
    try:
        value = json.loads(ask(prompt, payload))
    except (TypeError, json.JSONDecodeError) as exc:
        raise PhaseError("Expected a JSON object.") from exc
    if not isinstance(value, dict):
        raise PhaseError("Expected a JSON object.")
    return value


def short_text(value, limit, allow_empty=False):
    if isinstance(value, str):
        text = " ".join(value.split())
        if len(text) <= limit and (text or allow_empty):
            return text
    raise PhaseError("A required text field is missing or exceeds its length limit.")


def plan_question(ask, question, feedback):
    data = read_object(ask, PLANNER, {"question": question, "feedback": feedback})
    steps = data.get("steps")
    if not isinstance(steps, list) or not 2 <= len(steps) <= 5:
        raise PhaseError("Expected two to five plan steps.")
    return [short_text(step, 100) for step in steps]


def execute_plan(ask, question, plan, feedback):
    data = read_object(ask, EXECUTOR, {"question": question, "plan": plan, "feedback": feedback})
    facts = data.get("facts")
    if not isinstance(facts, list) or len(facts) > 6:
        raise PhaseError("Expected up to six intermediate facts.")
    return {
        "answer": short_text(data.get("answer"), 240, allow_empty=True),
        "explanation": short_text(data.get("explanation"), 320),
        "facts": [short_text(fact, 150) for fact in facts],
    }


def verify_solution(ask, question, solution):
    data = read_object(ask, VERIFIER, {"question": question, "candidate": solution})
    raw_checks = data.get("checks")
    if not isinstance(raw_checks, list) or len(raw_checks) != 2:
        raise PhaseError("Expected exactly two verification checks.")
    checks = {}
    for check in raw_checks:
        if not isinstance(check, dict):
            raise PhaseError("Invalid verification check.")
        name = check.get("check_name")
        passed = check.get("passed")
        if name not in ("answer", "constraints") or name in checks or type(passed) is not bool:
            raise PhaseError("Invalid check name or pass value.")
        checks[name] = {"check_name": name, "passed": passed,
                        "details": short_text(check.get("details"), 240)}
    if not solution["answer"] and checks["answer"]["passed"]:
        checks["answer"] = failure_check("answer", "The question needs more information.")
    result = [checks["answer"], checks["constraints"]]
    local_check = time_check(question, solution["answer"])
    if local_check is not None:
        result.append(local_check)
    return result


def failure_check(name, details):
    return {"check_name": name, "passed": False, "details": details}


def result(answer, explanation, plan, checks, retries, *, success=False):
    return {
        "answer": answer,
        "status": "success" if success else "failed",
        "reasoning_visible_to_user": explanation,
        "metadata": {"plan": " / ".join(plan), "checks": checks, "retries": retries},
    }


def solve(question, ask, max_retries=MAX_RETRIES):
    question = question.strip()
    if not question:
        return result("", "Enter a question.", [], [failure_check("input", "Question is empty.")], 0)
    if max_retries < 0:
        raise ValueError("max_retries must be non-negative")

    feedback = []
    for attempt in range(max_retries + 1):
        plan = []
        phase = "planner"
        try:
            plan = plan_question(ask, question, feedback)
            phase = "executor"
            candidate = execute_plan(ask, question, plan, feedback)
            phase = "verifier"
            checks = verify_solution(ask, question, candidate)
        except ProviderError as exc:
            return result("", str(exc), plan, [failure_check("provider", str(exc))], attempt)
        except PhaseError as exc:
            checks = [failure_check(phase, str(exc))]
        else:
            if all(check["passed"] for check in checks):
                return result(candidate["answer"], candidate["explanation"], plan, checks, attempt,
                              success=True)
        feedback = [check["details"] for check in checks if not check["passed"]]

    return result("", feedback[0], plan, checks, attempt)


def main():
    parser = argparse.ArgumentParser(description="Solve and verify a word problem.")
    parser.add_argument("question", nargs="?", help="question text, or read it interactively")
    args = parser.parse_args()
    question = args.question
    if question is None:
        if sys.stdin.isatty():
            print("Question: ", end="", file=sys.stderr, flush=True)
            question = sys.stdin.readline()
        else:
            question = sys.stdin.read()

    load_env()
    try:
        output = solve(question, groq_provider() if question.strip() else None)
    except ProviderError as exc:
        output = result("", str(exc), [], [failure_check("provider", str(exc))], 0)
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0 if output["status"] == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())
