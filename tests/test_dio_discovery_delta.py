import json
import tempfile
import unittest
from pathlib import Path

from scripts import dio_discovery_delta as delta


def sample_baseline():
    entries = [
        {
            "id": "tib-terminology-service-dio-odi-vocabulary",
            "title": "TIB Terminology Service record",
            "url": "https://terminology.tib.eu/ts/ontologies/dioodi?lang=en",
            "category": "registry-interoperability",
            "content_origin": "externally-maintained-terminology-service",
        },
        {
            "id": "cho-analysis",
            "title": "Independent commit-boundary analysis",
            "url": "https://example.net/independent-analysis",
            "category": "technical-analysis",
            "content_origin": "externally-authored",
        },
    ]
    events = [
        {
            "id": "SCF-2026-072",
            "date": "2026-12-16",
            "title": "DIO Measurement Methodology v0.1.1 is published as a revised preprint",
            "scope": [{"uri": "https://doi.org/10.5281/zenodo.25264409"}],
        }
    ]
    url_index = {
        delta.normalize_url(entries[0]["url"]): [
            {"source_type": "external_reception", "label": "External Reception: tib-record"}
        ],
        delta.normalize_url("https://known.example/record"): [
            {"source_type": "scf_scope", "label": "SCF-2026-072"}
        ],
        delta.normalize_url("https://zenodo.org/records/25264409"): [
            {"source_type": "scf_scope", "label": "SCF-2026-072"}
        ],
    }
    return {
        "external_reception": {
            "registry_version": "0.1.25",
            "generated_on": "2026-12-15",
            "entries": entries,
            "target_works": [
                {"id": "reference-model", "version": "0.9.0"},
            ],
        },
        "entries": entries,
        "work_items": [],
        "distribution_works": [],
        "events": events,
        "url_index": url_index,
        "doi_index": {
            "10.5281/zenodo.25264409": [
                {"source_type": "scf_scope", "label": "SCF-2026-072"}
            ]
        },
        "baseline_metadata": {
            "external_reception_version": "0.1.25",
            "external_reception_generated_on": "2026-12-15",
            "external_reception_entries": 2,
            "works_registry_version": "1.0",
            "work_count": 0,
            "distribution_registry_version": "1.0",
            "distribution_work_count": 0,
            "scf_event_count": 1,
            "latest_scf_event_id": "SCF-2026-072",
            "latest_scf_event_date": "2026-12-16",
            "latest_scf_event_title": events[0]["title"],
            "unique_known_urls": len(url_index),
            "known_dois": 1,
        },
    }


class DeltaDiscoveryTests(unittest.TestCase):
    def test_normalize_url_removes_tracking_and_fragment(self):
        self.assertEqual(
            delta.normalize_url("https://www.example.org/page/?utm_source=x&fbclid=123#section"),
            "https://example.org/page",
        )

    def test_zenodo_doi_url_matches_record_url_alias(self):
        baseline = sample_baseline()
        result = delta.classify_url(
            "https://zenodo.org/records/25264409", baseline
        )
        self.assertEqual(result["classification"], "already-in-scf")

    def test_unrelated_github_projects_are_not_mislabeled_as_author_controlled(self):
        baseline = sample_baseline()
        self.assertEqual(
            delta.classify_url("https://github.com/acme/example", baseline)["classification"],
            "new-external-candidate",
        )
        self.assertEqual(
            delta.classify_url("https://github.com/dan-beranek/example", baseline)["classification"],
            "first-party-or-author-controlled",
        )

    def test_external_reception_and_new_candidates_are_separated(self):
        baseline = sample_baseline()
        answers = [{
            "id": "registries",
            "status": "success",
            "citations": [
                {"url": "https://terminology.tib.eu/ts/ontologies/dioodi?lang=en", "snippet": "TIB"},
                {"url": "https://new-registry.example/record/123", "snippet": "New record"},
            ],
        }]
        result = delta.analyse_delta(answers, baseline)
        self.assertEqual(result["citation_counts"]["already-in-external-reception"], 1)
        self.assertEqual(result["citation_counts"]["new-external-candidate"], 1)
        self.assertEqual(result["unique_citations_compared"], 2)

    def test_dio_mf_prompt_uses_latest_scf_version(self):
        baseline = sample_baseline()
        prompt = delta.build_delta_prompt(
            {"id": "dio-mf", "question": "Find DIO-MF references."}, baseline
        )
        self.assertIn("v0.1.1", prompt)
        self.assertIn("10.5281/zenodo.25264409", prompt)
        self.assertIn("Do not present them as new discoveries", prompt)

    def test_rule_based_flags_catch_known_baseline_conflicts(self):
        baseline = sample_baseline()
        answers = [
            {"id": "registries", "answer": "TIB has no record. The latest version is v0.8.0."},
            {"id": "dio-mf", "answer": "DIO-MF was published as v0.1.0."},
            {"id": "independent-reception", "answer": "There are no independent third-party sources."},
            {"id": "semantic-connectome", "answer": "The term is used exclusively within DIO/ODI."},
        ]
        flags = delta.detect_consistency_flags(answers, baseline)
        codes = {item["code"] for item in flags}
        self.assertIn("contradicts-known-tib-record", codes)
        self.assertIn("stale-reference-model-version", codes)
        self.assertIn("omits-latest-dio-mf-version", codes)
        self.assertIn("overlooks-existing-independent-analysis", codes)
        self.assertIn("unsupported-global-exclusivity", codes)

    def test_tib_flag_does_not_confuse_missing_independent_confirmation_with_missing_record(self):
        baseline = sample_baseline()
        answers = [{
            "id": "registries",
            "answer": (
                "TIB Terminology Service: Already in baseline; the search context "
                "explicitly defers TIB until stable public record interfaces are available; "
                "no independent confirmation of a live record was found here."
            ),
        }]
        flags = delta.detect_consistency_flags(answers, baseline)
        self.assertNotIn(
            "contradicts-known-tib-record",
            {item["code"] for item in flags},
        )

    def test_load_baseline_indexes_registry_distribution_scf_and_doi_aliases(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "metadata").mkdir()
            (root / "semantic-change-feed").mkdir()
            files = {
                "metadata/external-reception.json": {
                    "registry_version": "0.1.0",
                    "generated_on": "2026-12-15",
                    "entries": [{"id": "registry", "url": "https://registry.example/dio-odi"}],
                    "target_works": [],
                },
                "metadata/works.json": {
                    "registry_version": "1.0",
                    "works": [{"id": "work", "version_doi": "10.5281/zenodo.12345"}],
                },
                "metadata/distributions.json": {
                    "registry_version": "1.0",
                    "works": [{
                        "work": "work",
                        "representations": [{
                            "id": "copy",
                            "url": "https://mirror.example/work",
                        }],
                    }],
                },
                "semantic-change-feed/events.json": {
                    "events": [{
                        "id": "SCF-2026-001",
                        "date": "2026-12-16",
                        "title": "Release recorded",
                        "scope": [{"uri": "https://doi.org/10.5281/zenodo.12345"}],
                        "evidence": {"sources": []},
                    }],
                },
            }
            for relative, value in files.items():
                target = root / relative
                target.write_text(json.dumps(value), encoding="utf-8")
            baseline = delta.load_baseline(root)
            self.assertIn(
                delta.normalize_url("https://registry.example/dio-odi"),
                baseline["url_index"],
            )
            self.assertIn(
                delta.normalize_url("https://mirror.example/work"),
                baseline["url_index"],
            )
            self.assertEqual(
                delta.classify_url("https://zenodo.org/records/12345", baseline)["classification"],
                "already-in-scf",
            )
            self.assertEqual(baseline["baseline_metadata"]["latest_scf_event_id"], "SCF-2026-001")


if __name__ == "__main__":
    unittest.main()
