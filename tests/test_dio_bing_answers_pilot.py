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
    seen_countries = []

    @staticmethod
    def request_answer(question, api_key, *, country, last_request_at):
        FakeAnswersClient.seen_countries.append(country)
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

    def test_canonical_baseline_and_all_delta_prompts_fit_request_budget(self):
        source_repo_dir = Path(__file__).resolve().parents[1] / "dio-odi-reference-model"
        if not source_repo_dir.is_dir():
            self.skipTest("canonical Reference Model checkout is not present")
        baseline = pilot.load_baseline(source_repo_dir)
        self.assertGreater(baseline["baseline_metadata"]["external_reception_entries"], 0)
        self.assertGreater(baseline["baseline_metadata"]["scf_event_count"], 0)
        prompts = [
            pilot.build_delta_prompt(question, baseline)
            for question in pilot.QUESTIONS
        ]
        self.assertEqual(len(prompts), 8)
        self.assertTrue(all(len(prompt) <= 7900 for prompt in prompts))
        mf_prompt = prompts[[q["id"] for q in pilot.QUESTIONS].index("dio-mf")]
        self.assertIn("Latest SCF-recorded DIO-MF preprint publication", mf_prompt)
        self.assertIn("SCF", mf_prompt)

    def test_answers_uses_sequential_fixed_scope(self):
        FakeAnswersClient.seen_countries.clear()
        with patch.object(pilot.time, "monotonic", return_value=10.0):
            results = pilot.collect_answers("test-key", FakeAnswersClient)
        self.assertEqual(len(results), 8)
        self.assertEqual(FakeAnswersClient.seen_countries, ["US"] * 7 + ["CZ"])
        self.assertTrue(all(result["status"] == "success" for result in results))
        self.assertEqual(results[0]["usage"]["response_headers"]["X-Request-Requests"], 1)

    def test_answers_stops_after_plan_or_authentication_error(self):
        class FailingClient(FakeAnswersClient):
            @staticmethod
            def request_answer(question, api_key, *, country, last_request_at):
                raise FakeAnswersError("Brave Answers returned HTTP 403 (unknown error)")
        results = pilot.collect_answers("test-key", FailingClient)
        self.assertEqual(results[0]["status"], "error")
        self.assertEqual(sum(r["status"] == "not-attempted" for r in results), 7)

    def test_main_reads_dedicated_answers_secret(self):
        report = {
            "answers": [],
            "unique_answer_citations": [],
            "bing": {},
            "errors": [],
        }
        with patch.dict(
            pilot.os.environ,
            {
                "BRAVE_ANSWERS_API_KEY": "answers-key",
                "BRAVE_SEARCH_API_KEY": "search-key-must-not-be-used",
                "BING_WEBMASTER_API_KEY": "bing-key",
            },
            clear=True,
        ), patch("sys.argv", ["dio_bing_answers_pilot.py", "--output-dir", "unused"]), \
             patch.object(pilot, "run_pilot", return_value=report) as run_pilot, \
             patch("builtins.print"):
            self.assertEqual(pilot.main(), 0)
        self.assertEqual(run_pilot.call_args.kwargs["answers_key"], "answers-key")
        self.assertEqual(run_pilot.call_args.kwargs["bing_key"], "bing-key")

    def test_markdown_is_review_only(self):
        report = {
            "generated_at": "2026-12-16T00:00:00+00:00",
            "answers_localization": {"US": 7, "CZ": 1},
            "answers": [],
            "bing": None,
            "unique_answer_citations": [],
            "errors": [],
        }
        rendered = pilot.render_markdown(report)
        self.assertIn("Review-only output", rendered)
        self.assertIn("US (7 prompts)", rendered)
        self.assertIn("CZ (1 prompt)", rendered)
        self.assertIn("auto-detected from the English question prompts", rendered)
        self.assertIn("Bing Webmaster", rendered)


if __name__ == "__main__":
    unittest.main()
