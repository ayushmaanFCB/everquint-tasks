import json
import unittest

from agent import ProviderError, solve
from prompts import EXECUTOR, PLANNER, VERIFIER


PLAN = {"steps": ["Identify the quantities", "Add the values"]}
SOLUTION = {"answer": "9 apples", "explanation": "3 red and 6 green apples make 9.",
            "facts": ["3 + 6 = 9"]}
QUESTION = "There are 3 red apples and 6 green apples. How many apples are there?"


def verification(passed):
    return {"checks": [
        {"check_name": "answer", "passed": passed, "details": "Check the total."},
        {"check_name": "constraints", "passed": True, "details": "Check the quantities."},
    ]}


def provider(*steps):
    replies = iter(steps)

    def ask(prompt, payload):
        expected_prompt, reply = next(replies)
        if prompt != expected_prompt:
            raise AssertionError("Unexpected phase")
        if isinstance(reply, Exception):
            raise reply
        return reply if isinstance(reply, str) else json.dumps(reply)

    return ask


class AgentTests(unittest.TestCase):
    def test_success_uses_pdf_output_schema(self):
        ask = provider((PLANNER, PLAN), (EXECUTOR, SOLUTION), (VERIFIER, verification(True)))
        result = solve(QUESTION, ask)
        self.assertEqual(set(result), {"answer", "status", "reasoning_visible_to_user", "metadata"})
        self.assertEqual(result["answer"], "9 apples")
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["metadata"]["retries"], 0)
        self.assertEqual(set(result["metadata"]), {"plan", "checks", "retries"})

    def test_retries_with_verifier_feedback(self):
        ask = provider((PLANNER, PLAN), (EXECUTOR, {**SOLUTION, "answer": "8 apples"}),
                       (VERIFIER, verification(False)),
                       (PLANNER, PLAN), (EXECUTOR, SOLUTION), (VERIFIER, verification(True)))

        def check_feedback(prompt, payload):
            if prompt == PLANNER and payload["feedback"]:
                self.assertEqual(payload["feedback"], ["Check the total."])
            return ask(prompt, payload)

        result = solve(QUESTION, check_feedback)
        self.assertEqual(result["answer"], "9 apples")
        self.assertEqual(result["metadata"]["retries"], 1)

    def test_stops_at_retry_limit(self):
        ask = provider(*[(PLANNER, PLAN), (EXECUTOR, SOLUTION),
                         (VERIFIER, verification(False))] * 3)
        result = solve(QUESTION, ask)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["answer"], "")
        self.assertEqual(result["metadata"]["retries"], 2)

    def test_malformed_json_retries(self):
        ask = provider((PLANNER, "{invalid"), (PLANNER, PLAN), (EXECUTOR, SOLUTION),
                       (VERIFIER, verification(True)))
        self.assertEqual(solve(QUESTION, ask)["metadata"]["retries"], 1)

    def test_verifier_requires_boolean_values(self):
        invalid = verification(True)
        invalid["checks"][0]["passed"] = "false"
        ask = provider((PLANNER, PLAN), (EXECUTOR, SOLUTION), (VERIFIER, invalid))
        result = solve(QUESTION, ask, max_retries=0)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["metadata"]["checks"][0]["check_name"], "verifier")

    def test_approved_blank_answer_fails(self):
        ask = provider((PLANNER, PLAN), (EXECUTOR, {**SOLUTION, "answer": ""}),
                       (VERIFIER, verification(True)))
        self.assertEqual(solve(QUESTION, ask, max_retries=0)["status"], "failed")

    def test_provider_error_does_not_retry_agent(self):
        ask = provider((PLANNER, ProviderError("Groq returned HTTP 401.")))
        result = solve(QUESTION, ask)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["metadata"]["retries"], 0)
        self.assertEqual(result["metadata"]["checks"][0]["check_name"], "provider")

    def test_clock_check_catches_incorrect_overnight_duration(self):
        question = "A bus leaves at 23:50 and arrives at 00:25 the next day. How long is the trip?"
        ask = provider((PLANNER, PLAN), (EXECUTOR, {**SOLUTION, "answer": "25 minutes"}),
                       (VERIFIER, verification(True)))
        result = solve(question, ask, max_retries=0)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["metadata"]["checks"][-1]["check_name"], "elapsed_time")

    def test_slot_check_catches_omitted_exact_fit(self):
        question = "A meeting needs 60 minutes. Free slots are 09:00-09:30 and 11:00-12:00."
        ask = provider((PLANNER, PLAN), (EXECUTOR, {**SOLUTION, "answer": "No slots"}),
                       (VERIFIER, verification(True)))
        result = solve(question, ask, max_retries=0)
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["metadata"]["checks"][-1]["check_name"], "slot_lengths")


if __name__ == "__main__":
    unittest.main()
