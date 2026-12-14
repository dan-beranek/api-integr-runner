"""Tests for the DIO central hub ORKG publisher."""
from __future__ import annotations

import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
MODULE = runpy.run_path(str(ROOT / "scripts/orkg_publish_dio_hub.py"))
GLOBALS = MODULE["main"].__globals__
ERROR = MODULE["DIOHubPublicationError"]


class DIOHubPublisherTests(unittest.TestCase):
    def test_write_api_preflight_checks_authenticated_identity_and_safe_route_probe(self):
        with (
            patch.object(
                MODULE["common"],
                "get_json",
                return_value={"id": "authenticated-user"},
            ) as get_json,
            patch.object(
                MODULE["common"],
                "request_bytes",
                return_value=(400, {}, b"invalid JSON"),
            ) as request,
        ):
            MODULE["verify_write_api_access"]("token")

        get_json.assert_called_once_with(
            "https://orkg.org/api/user",
            headers=MODULE["common"].api_headers("token"),
        )
        request.assert_called_once()
        args, kwargs = request.call_args
        self.assertEqual(args[0], "https://orkg.org/api/literals")
        self.assertEqual(kwargs["method"], "POST")
        self.assertEqual(kwargs["data"], b"{")
        self.assertEqual(
            kwargs["headers"]["Authorization"],
            "Bearer token",
        )

    def test_write_api_preflight_stops_when_token_has_no_authenticated_user(self):
        with (
            patch.object(MODULE["common"], "get_json", return_value={}),
            patch.object(MODULE["common"], "request_bytes") as request,
            self.assertRaisesRegex(ERROR, "authenticated user"),
        ):
            MODULE["verify_write_api_access"]("token")
        request.assert_not_called()

    def test_write_api_preflight_rejects_unavailable_or_unauthorized_literal_route(self):
        for status in (401, 403, 404, 405, 500):
            with (
                self.subTest(status=status),
                patch.object(
                    MODULE["common"],
                    "get_json",
                    return_value={"id": "authenticated-user"},
                ),
                patch.object(
                    MODULE["common"],
                    "request_bytes",
                    return_value=(status, {}, b""),
                ),
                self.assertRaisesRegex(
                    ERROR,
                    f"endpoint returned HTTP {status}",
                ),
            ):
                MODULE["verify_write_api_access"]("token")

    def test_existing_dio_hub_identity_is_pinned_and_not_recreated(self):
        self.assertEqual(MODULE["DIO_ID"], "R2000441")
        self.assertEqual(MODULE["DIO_LABEL"], "Digital Identity Optimization (DIO)")
        self.assertEqual(MODULE["DIO_URI"], "https://doi.org/10.5281/zenodo.21839422")
        self.assertEqual(MODULE["DIO_CLASS_ID"], "C123080")
        self.assertEqual(MODULE["DIO_CLASS_LABEL"], "theoretical framework")

    def test_hub_description_distinguishes_dio_from_odi(self):
        description = MODULE["DESCRIPTION"]
        self.assertIn("represented, recognized, connected, and interpreted", description)
        self.assertIn("rather than an individual page", description)
        self.assertIn("Ontology of Digital Identity (ODI)", description)
        self.assertIn("theoretical, research, and knowledge-infrastructure layer", description)

    def test_hub_metadata_has_one_canonical_vocabulary_url(self):
        self.assertEqual(
            MODULE["DIO_URLS"],
            ("https://vocab.danielberanek.cz/",),
        )

    def test_author_target_set_covers_hub_projects_and_software_releases(self):
        targets = set(MODULE["AUTHOR_TARGET_IDS"])
        self.assertTrue({
            "R2000441", "R2001013", "R2001062",
            "R2001063", "R2001064", "R2001065",
        }.issubset(targets))
        self.assertIn("R2001014", targets)
        self.assertIn("R2001055", targets)

    def test_related_edges_connect_corpus_resources_to_the_dio_hub(self):
        edges = MODULE["related_edges"]()
        self.assertEqual(len(edges), len(MODULE["RELATED_RESOURCES"]))
        self.assertEqual(len(edges), len(set(edges)))
        self.assertIn(("R2001062", "P15001", "R2000441"), edges)
        self.assertIn(("R2000526", "P15001", "R2000441"), edges)
        self.assertIn(("R2001055", "P15001", "R2000441"), edges)
        self.assertIn(("R2003153", "P15001", "R2000441"), edges)
        for record_id in (
            "R2000440",
            "R2001066", "R2001067",
            "R2001068", "R2001069",
            "R2001070", "R2001071",
        ):
            self.assertIn((record_id, "P15001", "R2000441"), edges)

    def test_paper_related_resource_falls_back_to_native_paper_endpoint(self):
        spec = {
            "id": "R2000524",
            "label": "Taxonomic Note",
            "classes": ["Paper"],
            "uri": None,
        }
        paper = {"id": spec["id"], "title": spec["label"]}
        import json
        with patch.object(
            MODULE["common"],
            "request_bytes",
            side_effect=[
                (404, {}, b""),
                (200, {}, json.dumps(paper).encode("utf-8")),
            ],
        ) as request:
            result = MODULE["verify_related_resource"]("token", spec)
        self.assertEqual(result["id"], spec["id"])
        self.assertEqual(request.call_count, 2)
        self.assertIn("/api/resources/R2000524", request.call_args_list[0].args[0])
        self.assertIn("/api/papers/R2000524", request.call_args_list[1].args[0])

    def test_non_paper_related_resource_does_not_use_paper_fallback(self):
        spec = {
            "id": "R2000441",
            "label": "Digital Identity Optimization (DIO)",
            "classes": ["C123080"],
            "uri": "https://doi.org/10.5281/zenodo.21839422",
        }
        with (
            patch.object(MODULE["common"], "request_bytes", return_value=(404, {}, b"")) as request,
            self.assertRaisesRegex(ERROR, "lookup returned HTTP 404"),
        ):
            MODULE["verify_related_resource"]("token", spec)
        request.assert_called_once()

    def test_taxonomy_leaves_are_not_flattened_into_direct_hub_links(self):
        direct_targets = {spec["id"] for spec in MODULE["RELATED_RESOURCES"]}
        self.assertIn("R2000526", direct_targets)
        for leaf_id in ("R2000527", "R2000528", "R2000529", "R2000530"):
            self.assertNotIn(leaf_id, direct_targets)

    def test_classless_reference_model_and_vocabulary_nodes_remain_classless(self):
        by_id = {spec["id"]: spec for spec in MODULE["RELATED_RESOURCES"]}
        for resource_id in ("R2001013", "R2001014", "R2001050", "R2001055", "R2000480"):
            self.assertEqual(by_id[resource_id]["classes"], [])

    def test_object_key_distinguishes_resources_from_literals(self):
        self.assertEqual(
            MODULE["object_key"]({"object": {"id": "R2000438", "label": "Daniel Beránek"}}),
            ("resource", "R2000438"),
        )
        self.assertEqual(
            MODULE["object_key"]({
                "object": {"id": "L1", "label": "DIO definition", "datatype": "xsd:string"}
            }),
            ("literal", "DIO definition", "xsd:string"),
        )

    def test_expected_property_state_accepts_absent_values_for_idempotent_repair(self):
        with patch.object(MODULE["common"], "get_statements", return_value=[]):
            rows = MODULE["assert_property_state"](
                "token",
                subject_id="R2001062",
                predicate_id="wikidata:P50",
                specs=[{"resource_id": "R2000438"}],
            )
        self.assertEqual(rows, [])

    def test_expected_property_state_rejects_conflicting_author_or_duplicate_value(self):
        conflict = [{"object": {"id": "R9999999", "label": "Other author"}}]
        with (
            patch.object(MODULE["common"], "get_statements", return_value=conflict),
            self.assertRaisesRegex(ERROR, "unexpected values"),
        ):
            MODULE["assert_property_state"](
                "token",
                subject_id="R2001062",
                predicate_id="wikidata:P50",
                specs=[{"resource_id": "R2000438"}],
            )

        duplicates = [
            {"object": {"id": "R2000438", "label": "Daniel Beránek"}},
            {"object": {"id": "R2000438", "label": "Daniel Beránek"}},
        ]
        with (
            patch.object(MODULE["common"], "get_statements", return_value=duplicates),
            self.assertRaisesRegex(ERROR, "multiple values"),
        ):
            MODULE["assert_property_state"](
                "token",
                subject_id="R2001062",
                predicate_id="wikidata:P50",
                specs=[{"resource_id": "R2000438"}],
            )

    def test_resource_identity_preflight_is_strict(self):
        import json

        expected = {
            spec["id"]: {
                "id": spec["id"],
                "label": spec["label"],
                "classes": spec["classes"],
                "uri": spec["uri"],
            }
            for spec in MODULE["RELATED_RESOURCES"]
        }
        expected["R2000438"] = {
            "id": "R2000438",
            "label": "Daniel Beránek",
            "classes": ["Author"],
            "uri": None,
        }
        expected["R278"] = {
            "id": "R278",
            "label": "Information Science",
            "classes": ["ResearchField"],
            "uri": None,
        }

        def request_for(records):
            def fake_request(url, **kwargs):
                resource_id = url.rstrip("/").rsplit("/", 1)[-1]
                record = records.get(resource_id)
                if record is None:
                    return (404, {}, b"")
                return (200, {}, json.dumps(record).encode("utf-8"))
            return fake_request

        with patch.object(
            MODULE["common"],
            "request_bytes",
            side_effect=request_for(expected),
        ):
            MODULE["verify_related_resources"]("token")

        first_id = MODULE["RELATED_RESOURCES"][0]["id"]
        conflicting = dict(expected)
        conflicting[first_id] = dict(expected[first_id], classes=[])
        with (
            patch.object(
                MODULE["common"],
                "request_bytes",
                side_effect=request_for(conflicting),
            ),
            self.assertRaisesRegex(ERROR, "changed class or canonical URI"),
        ):
            MODULE["verify_related_resources"]("token")

    def test_exact_edge_creation_is_read_back_and_idempotent(self):
        with (
            patch.dict(GLOBALS, exact_edge_rows=Mock(return_value=[])),
            patch.object(MODULE["common"], "post_entity", return_value="S-new") as post,
            patch.object(MODULE["common"], "verify_statement") as verify,
        ):
            statement_id, created = MODULE["ensure_statement"](
                "token", "R2001062", "P15001", "R2000441", "test"
            )
        self.assertEqual((statement_id, created), ("S-new", True))
        post.assert_called_once()
        verify.assert_called_once_with(
            "token", "S-new", "R2001062", "P15001", "R2000441"
        )

        with (
            patch.dict(
                GLOBALS,
                exact_edge_rows=Mock(return_value=[{"id": "S-existing"}]),
            ),
            patch.object(MODULE["common"], "post_entity") as post,
        ):
            statement_id, created = MODULE["ensure_statement"](
                "token", "R2001062", "P15001", "R2000441", "test"
            )
        self.assertEqual((statement_id, created), ("S-existing", False))
        post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
