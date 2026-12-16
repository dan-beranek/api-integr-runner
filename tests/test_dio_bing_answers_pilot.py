import importlib.util
import unittest
from pathlib import Path
from unittest.mock import patch

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "dio_bing_answers_pilot.py"
SPEC = importlib.util.spec_from_file_location("dio_bing_answers_pilot", MODULE_PATH)
pilot = importlib.util.module_from_spec(SPEC)
assert SPEC is not None and SPEC.loader is not None
SPEC.loader.exec_module(pilot)


class FakeAnswersError(Exception):
    pass


class FakeAnswersClient:
    BraveAnswersError = FakeAnswersError

    @staticmethod
    def request_answer(question, api_key, *, country, last_request_at):
        return (
            {
                "question": question,
                "answer": "Grounded answer.",
                "citations": [{"url": "https://example.org/source", "snippet": "Evidence."}],
                "usage": {"response_headers": {"X-Request-Requests": 1}},
            },
            10.0,
        )


class PilotTests(unittest.TestCase):
    def test_eight_distinct_questions(self):
        self.assertEqual(len(pilot.QUESTIONS), 8)
        self.assertEqual(len({item["id"] for item in pilot.QUESTIONS}), 8)

    def test_bing_query_filter_requires_context_for_acronyms(self):
        self.assertTrue(pilot.is_relevant_bing_query("Digital Identity Optimization"))
        self.assertTrue(pilot.is_relevant_bing_query("ODI ontology registry"))
        self.assertTrue(pilot.is_relevant_bing_query("Daniel Beránek"))
        self.assertFalse(pilot.is_relevant_bing_query("ODI"))
        self.assertFalse(pilot.is_relevant_bing_query("DIO"))
        self.assertFalse(pilot.is_relevant_bing_query("weather in Prague"))

    def test_answers_uses_sequential_fixed_scope(self):
        with patch.object(pilot.time, "monotonic", return_value=10.0):
            results = pilot.collect_answers("test-key", "CZ", FakeAnswersClient)
        self.assertEqual(len(results), 8)
        self.assertTrue(all(result["status"] == "success" for result in results))
        self.assertEqual(results[0]["usage"]["response_headers"]["X-Request-Requests"], 1)

    def test_answers_stops_after_plan_or_authentication_error(self):
        class FailingClient(FakeAnswersClient):
            @staticmethod
            def request_answer(question, api_key, *, country, last_request_at):
                raise FakeAnswersError("Brave Answers returned HTTP 403 (unknown error)")
        results = pilot.collect_answers("test-key", "CZ", FailingClient)
        self.assertEqual(results[0]["status"], "error")
        self.assertEqual(sum(r["status"] == "not-attempted" for r in results), 7)

    def test_markdown_is_review_only(self):
        report = {
            "generated_at": "2026-12-16T00:00:00+00:00",
            "answers_country": "CZ",
            "answers": [],
            "bing": None,
            "unique_answer_citations": [],
            "errors": [],
        }
        rendered = pilot.render_markdown(report)
        self.assertIn("Review-only output", rendered)
        self.assertIn("Bing Webmaster", rendered)


if __name__ == "__main__":
    unittest.main()
