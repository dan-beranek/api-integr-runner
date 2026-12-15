"""Tests for the full DIO-MF ORKG metadata and graph repair."""
from __future__ import annotations

import runpy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
MODULE = runpy.run_path(str(ROOT / "scripts/orkg_repair_dio_mf_paper.py"))


class DIOMFPaperRepairTests(unittest.TestCase):
    def test_target_identity_and_native_author_are_pinned(self):
        self.assertEqual(MODULE["PAPER_ID"], "R2003153")
        self.assertEqual(MODULE["PAPER_DOI"], "10.5281/zenodo.25141903")
        self.assertEqual(MODULE["PAPER_CONCEPT_DOI"], "10.5281/zenodo.25141903")
        self.assertEqual(MODULE["PAPER_VERSION_DOI"], "10.5281/zenodo.25141904")
        self.assertEqual(MODULE["PAPER_DOIS"], (
            "10.5281/zenodo.25141903",
            "10.5281/zenodo.25141904",
            "10.6084/m9.figshare.35308921",
            "10.13140/RG.2.2.13999.37285",
        ))
        self.assertEqual(
            MODULE["PUBLICATION_INFO"]["url"],
            "https://doi.org/10.5281/zenodo.25141903",
        )
        self.assertEqual(MODULE["AUTHOR_ID"], "R2000438")
        self.assertEqual(MODULE["AUTHOR_METADATA"]["identifiers"]["orcid"], [
            "0009-0004-0050-0264"
        ])


    def test_existing_method_landing_and_full_text_urls_are_allowed_migration_sources(self):
        allowed = MODULE["ALLOWED_PRIOR_PRIMARY_URLS"]
        self.assertIn(
            "https://method.danielberanek.cz/publications/dio-measurement-framework/0.1.0/",
            allowed,
        )
        self.assertIn(
            "https://method.danielberanek.cz/publications/dio-measurement-framework/0.1.0/full-text/",
            allowed,
        )

    def test_known_doi_url_accepts_http_and_dx_doi_resolver_variants(self):
        normalize = MODULE["canonical_known_doi_url"]
        self.assertEqual(
            normalize("http://dx.doi.org/10.13140/RG.2.2.13999.37285/"),
            "10.13140/RG.2.2.13999.37285",
        )
        self.assertEqual(
            normalize("https://doi.org/10.5281/zenodo.25141904"),
            "10.5281/zenodo.25141904",
        )
        self.assertIsNone(normalize("https://www.researchgate.net/publication/123"))
        self.assertIsNone(normalize("https://doi.org/10.1234/unknown"))

    def test_merge_payload_prioritizes_concept_doi_and_preserves_existing_dois(self):
        identifiers = {
            "doi": [
                "10.5281/zenodo.25141904",
                "10.6084/m9.figshare.35308921",
                "10.13140/RG.2.2.13999.37285",
                "10.1234/legacy-secondary",
            ],
            "orcid": ["0009-0004-0050-0264"],
        }
        merged, changed = MODULE["merge_required_doi_identifiers"](identifiers)
        self.assertTrue(changed)
        self.assertEqual(merged["doi"], [
            "10.5281/zenodo.25141903",
            "10.5281/zenodo.25141904",
            "10.6084/m9.figshare.35308921",
            "10.13140/RG.2.2.13999.37285",
            "10.1234/legacy-secondary",
        ])
        self.assertEqual(merged["orcid"], ["0009-0004-0050-0264"])

    def test_doi_url_statement_specs_start_with_concept_doi(self):
        specs = MODULE["metadata_literal_specs"]()
        doi_values = [
            label for predicate, label, datatype in specs
            if predicate == "P26" and datatype == "xsd:string"
        ]
        url_values = [
            label for predicate, label, datatype in specs
            if predicate == "url" and datatype == "xsd:anyURI"
        ]
        self.assertEqual(doi_values[:2], [
            "10.5281/zenodo.25141903",
            "10.5281/zenodo.25141904",
        ])
        self.assertEqual(url_values[:2], [
            "https://doi.org/10.5281/zenodo.25141903",
            "https://doi.org/10.5281/zenodo.25141904",
        ])

    def test_repair_includes_all_nine_manifest_references(self):
        references = MODULE["REFERENCE_PAPERS"]
        self.assertEqual(len(references), 8)
        self.assertEqual(
            len({item["doi"] for item in references if item.get("doi")}),
            7,
        )
        self.assertEqual(
            sum(1 for item in references if not item.get("doi")),
            1,
        )
        self.assertEqual(
            MODULE["REFERENCE_MODEL_ID"],
            "R2001055",
        )
        self.assertEqual(
            MODULE["REFERENCE_MODEL_DOI"],
            "10.5281/zenodo.24085589",
        )

    def test_reference_paper_creation_accepts_204_and_extracts_location_id(self):
        from unittest.mock import patch

        spec = MODULE["REFERENCE_PAPERS"][0]
        with patch.object(
            MODULE["common"],
            "request_bytes",
            return_value=(204, {"Location": "/api/papers/R7654321"}, b""),
        ) as request:
            paper_id = MODULE["create_reference_paper"]("token", spec)

        self.assertEqual(paper_id, "R7654321")
        self.assertEqual(request.call_count, 1)
        self.assertIn("/api/papers", request.call_args.args[0])

    def test_literal_lookup_falls_back_to_typed_things_endpoint_on_404(self):
        from json import dumps
        from urllib.parse import urlparse, parse_qs
        from unittest.mock import patch

        label = "https://doi.org/10.5281/zenodo.25141904"
        literal = {
            "id": "L7654321",
            "label": label,
            "datatype": "xsd:anyURI",
            "_class": "literal",
        }
        page = {"content": [literal]}
        with patch.object(
            MODULE["common"],
            "request_bytes",
            side_effect=[
                (404, {}, b""),
                (200, {}, dumps(page).encode("utf-8")),
            ],
        ) as request:
            matches = MODULE["common"].find_literals_by_exact_label(
                "token", label, "xsd:anyURI"
            )

        self.assertEqual(matches, [literal])
        self.assertEqual(request.call_count, 2)
        self.assertIn("/api/literals?", request.call_args_list[0].args[0])
        fallback_url = request.call_args_list[1].args[0]
        self.assertIn("/api/things?", fallback_url)
        fallback_params = parse_qs(urlparse(fallback_url).query)
        self.assertEqual(fallback_params.get("include"), ["Literal"])
        self.assertEqual(fallback_params.get("q"), [label])
        self.assertEqual(fallback_params.get("exact"), ["true"])

    def test_literal_lookup_fails_closed_when_both_collection_routes_fail(self):
        from unittest.mock import patch

        with patch.object(
            MODULE["common"],
            "request_bytes",
            side_effect=[
                (404, {}, b""),
                (404, {}, b""),
            ],
        ):
            with self.assertRaisesRegex(RuntimeError, r"HTTP 404 for https://orkg.org/api/things"):
                MODULE["common"].find_literals_by_exact_label(
                    "token", "a value", "xsd:string"
                )

    def test_reference_payload_preserves_authors_venue_year_and_identifiers(self):
        spec = MODULE["REFERENCE_PAPERS"][2]
        payload = MODULE["create_reference_payload"](spec)
        self.assertEqual(payload["title"], spec["title"])
        self.assertEqual(
            payload["research_fields"],
            [MODULE["REFERENCE_RESEARCH_FIELD_ID"]],
        )
        self.assertEqual(payload["identifiers"]["doi"], [spec["doi"]])
        self.assertIsInstance(payload["identifiers"]["doi"], list)
        self.assertTrue(all(isinstance(value, str) for value in payload["identifiers"]["doi"]))
        self.assertNotIn("contents", payload)
        self.assertNotIn("sdgs", payload)
        self.assertEqual(payload["publication_info"]["published_year"], 2010)
        self.assertEqual(payload["publication_info"]["published_in"], "Proceedings of the VLDB Endowment")
        self.assertEqual(
            [author["name"] for author in payload["authors"]],
            spec["authors"],
        )
        self.assertFalse(any("et al." in author["name"] for author in payload["authors"]))
        self.assertNotIn("contents", payload)
        self.assertNotIn("sdgs", payload)
        self.assertEqual(payload["extraction_method"], "MANUAL")

    def test_non_doi_technical_report_is_still_a_resolvable_reference(self):
        spec = next(
            item for item in MODULE["REFERENCE_PAPERS"]
            if item["title"].startswith("The PageRank citation ranking")
        )
        payload = MODULE["create_reference_payload"](spec)
        self.assertNotIn("doi", payload["identifiers"])
        self.assertEqual(
            payload["research_fields"],
            [MODULE["REFERENCE_RESEARCH_FIELD_ID"]],
        )
        self.assertEqual(payload["publication_info"]["url"], spec["url"])
        self.assertEqual(payload["publication_info"]["published_year"], 1999)

    def test_related_to_projection_covers_core_dio_and_related_publications(self):
        edges = MODULE["related_edges"]()
        self.assertEqual(len(edges), len(MODULE["RELATED_RESOURCES"]))
        self.assertIn(("R2003153", "P15001", "R2000441"), edges)
        for related_id in (
            "R2000437",
            "R2000442",
            "R2000463",
            "R2000482",
            "R2000524",
            "R2001008",
            "R2001013",
            "R2001050",
            "R2001055",
            "R2003156",
        ):
            self.assertIn(("R2003153", "P15001", related_id), edges)

    def test_citation_projection_uses_cites_not_related_to(self):
        ids = ["R100", "R101", "R102"]
        edges = MODULE["citation_edges"](ids)
        self.assertEqual(
            edges,
            [
                ("R2003153", "P121000", "R100"),
                ("R2003153", "P121000", "R101"),
                ("R2003153", "P121000", "R102"),
            ],
        )
        self.assertFalse(any(edge[1] == "P15001" for edge in edges))

    def test_native_doi_merge_is_additive_and_idempotent(self):
        merge = MODULE["merge_required_doi_identifiers"]
        original = {
            "doi": ["10.5281/zenodo.25141904"],
            "arxiv": ["2610.37407"],
        }
        merged, changed = merge(original)
        self.assertTrue(changed)
        self.assertEqual(merged["doi"], list(MODULE["PAPER_DOIS"]))
        self.assertEqual(merged["arxiv"], ["2610.37407"])

        repeated, changed_again = merge(merged)
        self.assertFalse(changed_again)
        self.assertEqual(repeated, merged)

    def test_doi_merge_readback_is_order_insensitive(self):
        current = {
            "doi": [
                "10.13140/RG.2.2.13999.37285",
                "10.6084/m9.figshare.35308921",
                "10.5281/zenodo.25141904",
                "10.5281/zenodo.25141903",
            ]
        }
        merged, changed = MODULE["merge_required_doi_identifiers"](current)
        self.assertFalse(changed)
        self.assertEqual(set(merged["doi"]), set(MODULE["PAPER_DOIS"]))

    def test_verify_target_paper_accepts_concept_doi_independent_of_api_array_order(self):
        from unittest.mock import patch

        paper = {
            "id": "R2003153",
            "title": MODULE["PAPER_TITLE"],
            "identifiers": {
                "doi": [
                    "10.13140/RG.2.2.13999.37285",
                    "10.6084/m9.figshare.35308921",
                    "10.5281/zenodo.25141904",
                    "10.5281/zenodo.25141903",
                ]
            },
        }
        with patch.object(MODULE["common"], "get_json", return_value=paper):
            result = MODULE["verify_target_paper"]("token", require_all_dois=False)
        self.assertEqual(result["id"], "R2003153")

    def test_paper_doi_values_accepts_native_list_and_legacy_string(self):
        read_dois = MODULE["paper_doi_values"]
        self.assertEqual(
            read_dois({"doi": list(MODULE["PAPER_DOIS"])}),
            list(MODULE["PAPER_DOIS"]),
        )
        self.assertEqual(
            read_dois({"doi": "10.5281/zenodo.25141904"}),
            ["10.5281/zenodo.25141904"],
        )

    def test_all_expected_metadata_graph_fields_are_present(self):
        specs = MODULE["metadata_literal_specs"]()
        for doi in MODULE["PAPER_DOIS"]:
            self.assertIn(("P26", doi, "xsd:string"), specs)
            self.assertIn(("url", f"https://doi.org/{doi}", "xsd:anyURI"), specs)
        self.assertEqual(
            sum(1 for predicate, _, _ in specs if predicate == "P26"),
            len(MODULE["PAPER_DOIS"]),
        )
        self.assertEqual(
            sum(1 for predicate, _, _ in specs if predicate == "url"),
            len(MODULE["PAPER_DOI_URLS"]) + 2,
        )
        self.assertIn(("wikidata:P577", "2026-12-13", "xsd:date"), specs)
        self.assertIn(
            ("url", "https://method.danielberanek.cz/publications/dio-measurement-framework/0.1.0/full-text/", "xsd:anyURI"),
            specs,
        )
        self.assertIn(("description", MODULE["ABSTRACT"], "xsd:string"), specs)

    def test_paper_related_resource_falls_back_to_native_paper_endpoint(self):
        spec = {
            "id": "R2000524",
            "label": "From Entity Resolution Anomalies to Reconstruction Failure Modes: A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO)",
            "classes": ["Paper"],
            "uri": None,
        }
        paper = {
            "id": spec["id"],
            "title": spec["label"],
            "identifiers": {"doi": ["10.5281/zenodo.23269323"]},
        }
        from unittest.mock import patch
        from json import dumps
        with patch.object(
            MODULE["common"],
            "request_bytes",
            side_effect=[
                (404, {}, b""),
                (200, {}, dumps(paper).encode("utf-8")),
            ],
        ) as request:
            result = MODULE["verify_related_resource"]("token", spec)
        self.assertEqual(result["id"], spec["id"])
        self.assertEqual(result["title"], spec["label"])
        self.assertEqual(request.call_count, 2)
        self.assertIn("/api/resources/R2000524", request.call_args_list[0].args[0])
        self.assertIn("/api/papers/R2000524", request.call_args_list[1].args[0])

    def test_dataset_404_falls_back_to_exact_label_and_pinned_id(self):
        from json import dumps
        from unittest.mock import patch

        spec = {
            "id": "R2000442",
            "label": "Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition",
            "classes": ["Dataset"],
            "uri": None,
        }
        dataset = {
            "id": spec["id"],
            "label": spec["label"],
            "classes": ["Dataset"],
            "uri": None,
        }
        lookup = {"content": [dataset]}
        with patch.object(
            MODULE["common"],
            "request_bytes",
            side_effect=[
                (404, {}, b""),
                (200, {}, dumps(lookup).encode("utf-8")),
            ],
        ) as request:
            result = MODULE["verify_related_resource"]("token", spec)

        self.assertEqual(result["id"], spec["id"])
        self.assertEqual(result["classes"], ["Dataset"])
        self.assertEqual(request.call_count, 2)
        self.assertIn("/api/resources/R2000442", request.call_args_list[0].args[0])
        self.assertIn("/api/resources?q=", request.call_args_list[1].args[0])

    def test_dataset_exact_label_fallback_does_not_adopt_different_id(self):
        from json import dumps
        from unittest.mock import patch

        spec = {
            "id": "R2000442",
            "label": "Manifest",
            "classes": ["Dataset"],
            "uri": None,
        }
        lookup = {
            "content": [{
                "id": "R9999999",
                "label": "Manifest",
                "classes": ["Dataset"],
                "uri": None,
            }]
        }
        with patch.object(
            MODULE["common"],
            "request_bytes",
            side_effect=[
                (404, {}, b""),
                (200, {}, dumps(lookup).encode("utf-8")),
            ],
        ):
            with self.assertRaisesRegex(
                RuntimeError, "resolved to ID 'R9999999', expected R2000442"
            ):
                MODULE["verify_related_resource"]("token", spec)

    def test_dataset_exact_label_fallback_fails_if_missing_or_ambiguous(self):
        from json import dumps
        from unittest.mock import patch

        spec = {
            "id": "R2000442",
            "label": "Manifest",
            "classes": ["Dataset"],
            "uri": None,
        }
        for content in ([], [
            {"id": "R2000442", "label": "Manifest", "classes": ["Dataset"]},
            {"id": "R9999999", "label": "Manifest", "classes": ["Dataset"]},
        ]):
            with patch.object(
                MODULE["common"],
                "request_bytes",
                side_effect=[
                    (404, {}, b""),
                    (200, {}, dumps({"content": content}).encode("utf-8")),
                ],
            ):
                with self.assertRaises(RuntimeError):
                    MODULE["verify_related_resource"]("token", spec)

    def test_paper_related_resource_fails_closed_if_both_endpoints_miss(self):
        spec = {
            "id": "R2000524",
            "label": "Taxonomic Note",
            "classes": ["Paper"],
            "uri": None,
        }
        from unittest.mock import patch
        with patch.object(
            MODULE["common"],
            "request_bytes",
            side_effect=[(404, {}, b""), (404, {}, b"")],
        ):
            with self.assertRaisesRegex(RuntimeError, "native Paper lookup returned HTTP 404"):
                MODULE["verify_related_resource"]("token", spec)

    def test_graph_predicates_cover_author_field_citation_and_provenance(self):
        predicates = set(MODULE["PREDICATES"])
        for expected in (
            ("wikidata:P50", "author"),
            ("P30", "research field"),
            ("P121000", "Cites"),
            ("P15001", "related to"),
            ("wikidata:P144", "based on"),
        ):
            self.assertIn(expected, predicates)

    def test_predicate_id_404_falls_back_to_exact_label_lookup(self):
        from json import dumps
        from unittest.mock import patch

        predicate = {"id": "P26", "label": "doi"}
        lookup = {"content": [predicate]}
        with patch.object(
            MODULE["common"],
            "request_bytes",
            side_effect=[
                (404, {}, b""),
                (200, {}, dumps(lookup).encode("utf-8")),
            ],
        ) as request:
            result = MODULE["verify_predicate"]("token", "P26", "doi")

        self.assertEqual(result, predicate)
        self.assertEqual(request.call_count, 2)
        self.assertIn("/api/predicates/P26", request.call_args_list[0].args[0])
        self.assertIn(
            "/api/predicates?q=doi&exact=true",
            request.call_args_list[1].args[0],
        )

    def test_predicate_fallback_does_not_substitute_a_different_id(self):
        from json import dumps
        from unittest.mock import patch

        lookup = {"content": [{"id": "P999", "label": "doi"}]}
        with patch.object(
            MODULE["common"],
            "request_bytes",
            side_effect=[
                (404, {}, b""),
                (200, {}, dumps(lookup).encode("utf-8")),
            ],
        ):
            with self.assertRaisesRegex(
                RuntimeError, "resolved to ID 'P999', expected P26"
            ):
                MODULE["verify_predicate"]("token", "P26", "doi")

    def test_publication_venue_accepts_string_write_and_resource_read_shapes(self):
        normalize = MODULE["publication_venue_label"]
        self.assertEqual(normalize("Zenodo"), "Zenodo")
        self.assertEqual(
            normalize({"id": "R12345", "label": "Zenodo"}),
            "Zenodo",
        )
        self.assertEqual(normalize({"id": "R12345", "label": "Figshare"}), "Figshare")
        self.assertIsNone(normalize({"id": "R12345"}))
        self.assertIsNone(normalize(None))

    def test_publication_info_value_matching_normalizes_venue_resource(self):
        matches = MODULE["publication_info_value_matches"]
        self.assertTrue(
            matches(
                "published_in",
                {"id": "R12345", "label": "Zenodo"},
                "Zenodo",
            )
        )
        self.assertFalse(
            matches(
                "published_in",
                {"id": "R12345", "label": "Figshare"},
                "Zenodo",
            )
        )
        self.assertTrue(matches("published_year", 2026, 2026))
        self.assertFalse(matches("published_year", 2025, 2026))

    def test_reference_model_release_is_cited_and_based_on(self):
        self.assertEqual(MODULE["REFERENCE_MODEL_ID"], "R2001055")
        self.assertEqual(
            MODULE["BASED_ON_PREDICATE_ID"],
            "wikidata:P144",
        )
        self.assertEqual(MODULE["CITES_PREDICATE_ID"], "P121000")

    def test_contribution_and_methodology_identity_are_pinned(self):
        self.assertEqual(MODULE["CONTRIBUTION_LABEL"], (
            "Metric configurations as the object of observation and cross-metric "
            "relationships as the subject of analysis"
        ))
        self.assertEqual(MODULE["METHOD_ID"], "R2003156")
        self.assertEqual(MODULE["INTRODUCES_PREDICATE_ID"], "P20115")


if __name__ == "__main__":
    unittest.main()
