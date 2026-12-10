"""Tests for the ORKG publisher of Constraining the Commit Boundary arXiv v2."""
from __future__ import annotations

import runpy
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
MODULE = runpy.run_path(
    str(ROOT / "scripts/orkg_publish_constraining_commit_boundary.py")
)


def atom_record(version: int = 2) -> bytes:
    return f"""<?xml version="1.0" encoding="UTF-8"?>
    <feed xmlns="http://www.w3.org/2005/Atom">
      <entry>
        <id>http://arxiv.org/abs/2610.37407v{version}</id>
        <published>2026-10-27T15:22:00Z</published>
        <updated>2026-11-05T00:52:52Z</updated>
        <title>Constraining the Commit Boundary: A DIO/ODI-Informed Authorization Guardrail for Agentic Entity Resolution</title>
      </entry>
    </feed>
    """.encode("utf-8")


class ConstrainingCommitBoundaryPublicationTests(unittest.TestCase):
    def test_publication_identity_is_exactly_arxiv_v2(self):
        self.assertEqual(MODULE["ARXIV_ID"], "2610.37407")
        self.assertEqual(MODULE["ARXIV_DOI"], "10.48550/arXiv.2610.37407")
        self.assertEqual(MODULE["ARXIV_VERSION"], "v2")
        self.assertEqual(
            MODULE["ARXIV_VERSION_URL"],
            "https://arxiv.org/abs/2610.37407v2",
        )
        self.assertEqual(MODULE["FIRST_SUBMITTED_DATE"], "2026-10-27")
        self.assertEqual(MODULE["VERSION_DATE"], "2026-11-05")
        self.assertEqual(MODULE["PUBLICATION_DATE"], "2026-11-05")

    def test_atom_parser_extracts_the_versioned_identifier_and_dates(self):
        record = MODULE["parse_arxiv_record"](atom_record(2))
        self.assertEqual(record["version"], 2)
        self.assertEqual(record["published_date"], "2026-10-27")
        self.assertEqual(record["updated_date"], "2026-11-05")
        self.assertEqual(record["title"], MODULE["TITLE"])

    def test_arxiv_preflight_accepts_only_the_expected_v2_record(self):
        common = MODULE["common"]
        with patch.object(
            common, "request_bytes", return_value=(200, {}, atom_record(2))
        ):
            record = MODULE["verify_arxiv_v2"]
            verified = record()
        self.assertEqual(verified["version"], 2)
        self.assertEqual(verified["updated_date"], "2026-11-05")

    def test_arxiv_preflight_rejects_v1(self):
        common = MODULE["common"]
        with patch.object(
            common, "request_bytes", return_value=(200, {}, atom_record(1))
        ):
            with self.assertRaises(common.SafeFailure):
                MODULE["verify_arxiv_v2"]()

    def test_exact_37_references_from_v2_are_unique(self):
        references = MODULE["REFERENCES"]
        self.assertEqual(len(references), 37)
        self.assertEqual(len({item["uri"] for item in references}), 37)
        self.assertEqual(
            {item["existing_id"] for item in references if item.get("existing_id")},
            {
                "R2000464", "R2000472", "R2000514", "R2000518", "R2000520",
                "R2000465", "R2000521", "R2000467", "R2000522", "R2000468",
                "R2000463", "R2000442", "R2000482", "R2000524",
            },
        )

    def test_all_fourteen_existing_references_have_complete_orkg_snapshots(self):
        expected = {
            "R2000464": ('Ayoala & Fisher (2022) — Improving "entity linking" between texts and knowledge bases',
                         "https://www.amazon.science/blog/improving-entity-linking-between-texts-and-knowledge-bases", []),
            "R2000472": ("Cemri et al. (2025) — Why Do Multi-Agent LLM Systems Fail?",
                         "https://neurips.cc/virtual/2025/poster/121528", []),
            "R2000514": ("Christophides et al. (2020) — An Overview of End-to-End Entity Resolution for Big Data",
                         "https://doi.org/10.1145/3418896", []),
            "R2000518": ("ISO/IEC (2025) — ISO/IEC 24760-1:2025: Information security, cybersecurity and privacy protection — A framework for identity management — Part 1: Core concepts and terminology",
                         "https://www.iso.org/standard/24760-1", []),
            "R2000520": ("Lee & See (2004) — Trust in Automation: Designing for Appropriate Reliance",
                         "https://doi.org/10.1518/hfes.46.1.50_30392", []),
            "R2000465": ("Provatorova et al. (2021) — Robustness Evaluation of Entity Disambiguation Using Prior Probes: the Case of Entity Overshadowing",
                         "https://doi.org/10.18653/v1/2021.emnlp-main.820", []),
            "R2000521": ("Talburt & Zhou (2015) — Entity Information Life Cycle for Big Data",
                         "https://doi.org/10.1016/C2013-0-18748-X", []),
            "R2000467": ("Wang et al. (2025) — Match, Compare, or Select? An Investigation of Large Language Models for Entity Matching",
                         "https://aclanthology.org/2025.coling-main.8/", []),
            "R2000522": ("Weick, Sutcliffe & Obstfeld (2005) — Organizing and the Process of Sensemaking",
                         "https://doi.org/10.1287/orsc.1050.0133", []),
            "R2000468": ("Zaporojets et al. (2022) — TempEL: Linking Dynamically Evolving and Newly Emerging Entities",
                         "https://doi.org/10.52202/068431-0135", []),
            "R2000463": ("The Crisis of Entity Resolution in Heterogeneous AI Environments: Data, Financial, and Semantic Dimensions",
                         None, ["Paper"]),
            "R2000442": ("Manifest of Digital Identity Optimization (DIO) and Ontology of Digital Identity (ODI): Canonical Multilingual Edition",
                         None, ["Dataset"]),
            "R2000482": ("Minimum Viable Digital Identity Optimization (DIO): From Adversarial Reduction to the Semantic Field Dynamics of Digital Identity",
                         None, ["Paper"]),
            "R2000524": ("From Entity Resolution Anomalies to Reconstruction Failure Modes: A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO)",
                         None, ["Paper"]),
        }
        references = {
            item["existing_id"]: item for item in MODULE["REFERENCES"]
            if item.get("existing_id")
        }
        self.assertEqual(set(references), set(expected))
        for resource_id, (label, uri, classes) in expected.items():
            with self.subTest(resource_id=resource_id):
                item = references[resource_id]
                self.assertEqual(item["resource_label"], label)
                self.assertEqual(item["resource_uri"], uri)
                self.assertEqual(item["resource_classes"], classes)

    def test_existing_resource_verification_uses_orkg_label_uri_and_classes(self):
        verify = MODULE["verify_reference_resource"]
        for reference in MODULE["REFERENCES"]:
            resource_id = reference.get("existing_id")
            if not resource_id:
                continue
            entity = {
                "id": resource_id,
                "label": reference["resource_label"],
                "uri": reference["resource_uri"],
                "classes": reference["resource_classes"],
            }
            with self.subTest(resource_id=resource_id):
                with patch.object(MODULE["common"], "get_json", return_value=entity):
                    self.assertEqual(verify("token", reference)["id"], resource_id)

    def test_existing_resource_verification_rejects_identity_drift(self):
        reference = next(
            item for item in MODULE["REFERENCES"]
            if item.get("existing_id") == "R2000482"
        )
        base = {
            "id": "R2000482",
            "label": reference["resource_label"],
            "uri": reference["resource_uri"],
            "classes": reference["resource_classes"],
        }
        for changed in (
            {**base, "label": "Unexpected MVDIO label"},
            {**base, "uri": "https://doi.org/10.5281/zenodo.23226205"},
            {**base, "classes": []},
            {**base, "id": "R9999999"},
        ):
            with self.subTest(changed=changed):
                with patch.object(MODULE["common"], "get_json", return_value=changed):
                    with self.assertRaises(MODULE["common"].SafeFailure):
                        MODULE["verify_reference_resource"]("token", reference)

    def test_uri_resolution_reuses_existing_resource_even_when_orkg_label_differs(self):
        reference = next(
            item for item in MODULE["REFERENCES"]
            if item["label"].startswith("Altman (1999)")
        )
        resource = {
            "id": "R9912345",
            "label": "Legacy ORKG label retained verbatim",
            "uri": reference["uri"],
            "classes": [],
        }
        with patch.object(
            MODULE["common"], "find_resources_by_uri", return_value=[resource]
        ):
            resolved = MODULE["resolve_reference_by_uri"]("token", reference)
        self.assertEqual(resolved["id"], "R9912345")
        self.assertEqual(resolved["label"], "Legacy ORKG label retained verbatim")

    def test_uri_resolution_rejects_duplicate_exact_uri_records(self):
        reference = next(
            item for item in MODULE["REFERENCES"]
            if item["label"].startswith("Altman (1999)")
        )
        resources = [
            {"id": "R9912345", "label": "One", "uri": reference["uri"], "classes": []},
            {"id": "R9912346", "label": "Two", "uri": reference["uri"], "classes": []},
        ]
        with patch.object(
            MODULE["common"], "find_resources_by_uri", return_value=resources
        ):
            with self.assertRaises(MODULE["common"].SafeFailure):
                MODULE["resolve_reference_by_uri"]("token", reference)

    def test_uri_resolution_does_not_adopt_label_only_matches(self):
        reference = next(
            item for item in MODULE["REFERENCES"]
            if item["label"].startswith("Altman (1999)")
        )
        with patch.object(
            MODULE["common"], "find_resources_by_uri", return_value=[]
        ):
            self.assertIsNone(
                MODULE["resolve_reference_by_uri"]("token", reference)
            )

    def test_preflight_returns_existing_id_for_recorded_orkg_resources(self):
        reference = next(
            item for item in MODULE["REFERENCES"]
            if item.get("existing_id") == "R2000482"
        )
        entity = {
            "id": "R2000482",
            "label": reference["resource_label"],
            "uri": reference["resource_uri"],
            "classes": reference["resource_classes"],
        }
        with patch.object(MODULE["common"], "get_json", return_value=entity):
            self.assertEqual(
                MODULE["preflight_reference"]("token", reference),
                "R2000482",
            )

    def test_ensure_reference_resource_reuses_exact_orkg_id_without_mutation(self):
        reference = next(
            item for item in MODULE["REFERENCES"]
            if item.get("existing_id") == "R2000482"
        )
        entity = {
            "id": "R2000482",
            "label": reference["resource_label"],
            "uri": reference["resource_uri"],
            "classes": reference["resource_classes"],
        }
        with patch.object(MODULE["common"], "get_json", return_value=entity):
            with patch.object(MODULE["common"], "post_entity") as post:
                self.assertEqual(
                    MODULE["ensure_reference_resource"]("token", reference),
                    ("R2000482", False),
                )
                post.assert_not_called()

    def test_exact_uri_match_is_reused_and_its_existing_label_is_not_rewritten(self):
        reference = next(
            item for item in MODULE["REFERENCES"]
            if item["label"].startswith("Altman (1999)")
        )
        entity = {
            "id": "R9912345",
            "label": "Existing ORKG label",
            "uri": reference["uri"],
            "classes": [],
        }
        with patch.object(
            MODULE["common"], "find_resources_by_uri", return_value=[entity]
        ):
            self.assertEqual(
                MODULE["ensure_reference_resource"]("token", reference),
                ("R9912345", False),
            )

    def test_prior_dio_odi_works_are_citations_not_derivation_sources(self):
        references = MODULE["REFERENCES"]
        by_id = {
            item.get("existing_id"): item
            for item in references
            if item.get("existing_id")
        }
        self.assertEqual(
            set(by_id),
            {
                "R2000464", "R2000472", "R2000514", "R2000518", "R2000520",
                "R2000465", "R2000521", "R2000467", "R2000522", "R2000468",
                "R2000463", "R2000442", "R2000482", "R2000524",
            },
        )
        self.assertEqual(
            {resource_id for resource_id in by_id if resource_id in {
                "R2000463", "R2000442", "R2000482", "R2000524"
            }},
            {"R2000463", "R2000442", "R2000482", "R2000524"},
        )
        self.assertEqual(
            MODULE["FORBIDDEN_PAPER_PREDICATES"],
            {"wikidata:P144", "P49028"},
        )
        self.assertNotIn("BASED_ON_PREDICATE", MODULE)

    def test_canonical_subjects_reuse_nineteen_reference_vocabulary_uris(self):
        subjects = MODULE["CANONICAL_SUBJECTS"]
        self.assertEqual(len(subjects), 19)
        self.assertEqual(len({local_id for _, local_id in subjects}), 19)
        uris = {
            MODULE["subject_uri"](label, local_id, MODULE["VOCAB_NAMESPACE"])
            for label, local_id in subjects
        }
        self.assertEqual(len(uris), 19)
        self.assertTrue(
            all(uri.startswith(MODULE["VOCAB_NAMESPACE"]) for uri in uris)
        )
        self.assertIn(
            "https://vocab.danielberanek.cz/dio-odi/#EntityOmission",
            uris,
        )

    def test_local_subjects_are_separate_from_the_canonical_vocabulary(self):
        subjects = MODULE["LOCAL_SUBJECTS"]
        self.assertEqual(len(subjects), 7)
        uris = {
            MODULE["subject_uri"](label, local_id, MODULE["MAPPING_NAMESPACE"])
            for label, local_id in subjects
        }
        self.assertEqual(len(uris), 7)
        self.assertTrue(
            all(uri.startswith(MODULE["MAPPING_NAMESPACE"]) for uri in uris)
        )
        self.assertNotEqual(
            MODULE["MAPPING_NAMESPACE"], MODULE["VOCAB_NAMESPACE"]
        )
        self.assertIn(
            "https://vocab.danielberanek.cz/mappings/agentic-er-architecture/#ApparentVerification",
            uris,
        )

    def test_version_literal_resolution_reuses_the_earliest_exact_literal(self):
        common = MODULE["common"]
        matches = [
            {
                "id": "L1269027",
                "label": "v2",
                "datatype": "xsd:string",
                "created_at": "2024-09-06T09:58:01.779085712+02:00",
            },
            {
                "id": "L1073422",
                "label": "v2",
                "datatype": "xsd:string",
                "created_at": "2023-07-22T18:11:31.707975+02:00",
            },
        ]
        readbacks = {
            item["id"]: dict(item)
            for item in matches
        }
        statements = []

        def read_literal(url, headers=None):
            literal_id = url.rsplit("/", 1)[-1]
            return readbacks[literal_id]

        with patch.object(common, "find_literals_by_exact_label", return_value=matches):
            with patch.object(common, "get_json", side_effect=read_literal):
                with patch.object(common, "ensure_literal") as create_literal:
                    with patch.object(
                        common, "ensure_statement", return_value=("S123", True)
                    ) as ensure_statement:
                        MODULE["ensure_paper_version_literal_statement"](
                            "token", "R2001008", statements
                        )

        create_literal.assert_not_called()
        ensure_statement.assert_called_once_with(
            "token", "R2001008", "SCHEMAORG:version", "L1073422"
        )
        self.assertEqual(
            statements,
            [("S123", "R2001008", "SCHEMAORG:version", "L1073422")],
        )

    def test_version_literal_resolution_rejects_mismatched_readback(self):
        common = MODULE["common"]
        matches = [
            {
                "id": "L1073422",
                "label": "v2",
                "datatype": "xsd:string",
                "created_at": "2023-07-22T18:11:31.707975+02:00",
            },
            {
                "id": "L1269027",
                "label": "v2",
                "datatype": "xsd:string",
                "created_at": "2024-09-06T09:58:01.779085712+02:00",
            },
        ]

        def read_literal(url, headers=None):
            literal_id = url.rsplit("/", 1)[-1]
            if literal_id == "L1269027":
                return {"id": literal_id, "label": "V2", "datatype": "xsd:string"}
            return matches[0]

        with patch.object(common, "find_literals_by_exact_label", return_value=matches):
            with patch.object(common, "get_json", side_effect=read_literal):
                with self.assertRaises(common.SafeFailure):
                    MODULE["ensure_paper_version_literal_statement"](
                        "token", "R2001008", []
                    )

    def test_existing_paper_graph_accepts_the_canonical_native_author_list_on_resume(self):
        common = MODULE["common"]
        paper_rows = [
            {
                "subject": {"id": "R2001008"},
                "predicate": {"id": "hasAuthors", "label": "authors"},
                "object": {"id": "R2001009", "label": "authors list"},
            },
            {
                "subject": {"id": "R2001008"},
                "predicate": {"id": "P26", "label": "doi"},
                "object": {"id": "L4128011", "label": MODULE["ARXIV_DOI"]},
            },
            {
                "subject": {"id": "R2001008"},
                "predicate": {"id": "url", "label": "url"},
                "object": {"id": "L4128012", "label": MODULE["ARXIV_VERSION_URL"]},
            },
        ]
        author_list_rows = [
            {
                "subject": {"id": "R2001009"},
                "predicate": {"id": "hasListElement", "label": "has list element"},
                "object": {"id": MODULE["AUTHOR_ID"], "label": MODULE["AUTHOR_LABEL"]},
            }
        ]

        def read_statements(token, subject_id=None, predicate_id=None, object_id=None):
            if subject_id == "R2001008":
                return paper_rows
            if subject_id == "R2001009":
                return author_list_rows
            self.fail(f"Unexpected statement lookup for {subject_id!r}")

        with patch.object(common, "get_statements", side_effect=read_statements):
            with patch.object(
                common, "get_json",
                return_value={"id": "R2001009", "classes": ["List"]},
            ):
                MODULE["inspect_existing_paper_graph"](
                    "token", "R2001008", "cites", set(), set(), "R2001010"
                )

    def test_existing_paper_graph_rejects_a_different_native_author_list(self):
        common = MODULE["common"]
        paper_rows = [
            {
                "subject": {"id": "R2001008"},
                "predicate": {"id": "hasAuthors"},
                "object": {"id": "R2001009"},
            }
        ]
        author_list_rows = [
            {
                "subject": {"id": "R2001009"},
                "predicate": {"id": "hasListElement"},
                "object": {"id": "R9999999", "label": "Unexpected author"},
            }
        ]

        def read_statements(token, subject_id=None, predicate_id=None, object_id=None):
            if subject_id == "R2001008":
                return paper_rows
            if subject_id == "R2001009":
                return author_list_rows
            self.fail(f"Unexpected statement lookup for {subject_id!r}")

        with patch.object(common, "get_statements", side_effect=read_statements):
            with patch.object(
                common, "get_json",
                return_value={"id": "R2001009", "classes": ["List"]},
            ):
                with self.assertRaises(common.SafeFailure):
                    MODULE["inspect_existing_paper_graph"](
                        "token", "R2001008", "cites", set(), set(), "R2001010"
                    )

    def test_native_contribution_identity_and_scope_are_explicit(self):
        self.assertEqual(MODULE["PAPER_CONTRIBUTION_PREDICATE"], "P31")
        self.assertEqual(MODULE["CONTRIBUTION_DESCRIPTION_PREDICATE"], "P14")
        self.assertEqual(MODULE["CONTRIBUTION_PROBLEM_PREDICATE"], "P32")
        self.assertEqual(MODULE["CONTRIBUTION_CLASS_ID"], "Contribution")
        self.assertEqual(MODULE["PROBLEM_CLASS_ID"], "Problem")
        self.assertEqual(
            MODULE["CONTRIBUTION_LABEL"],
            "Commit-Boundary Authorization Guardrail",
        )
        self.assertIn("conceptual architecture", MODULE["CONTRIBUTION_DESCRIPTION"])
        self.assertIn("does not report an implemented", MODULE["CONTRIBUTION_DESCRIPTION"])

    def test_preflight_problem_resource_requires_one_exact_classed_resource(self):
        common = MODULE["common"]
        match = {"id": "R9911001", "label": MODULE["CONTRIBUTION_PROBLEM_LABEL"]}
        with patch.object(common, "find_resources_by_exact_label", return_value=[match]):
            with patch.object(
                common, "verify_entity",
                return_value={"id": "R9911001", "label": MODULE["CONTRIBUTION_PROBLEM_LABEL"],
                              "classes": ["Problem"]},
            ) as verify:
                self.assertEqual(MODULE["preflight_problem_resource"]("token"), "R9911001")
                verify.assert_called_once_with(
                    "token", "resources", "R9911001",
                    MODULE["CONTRIBUTION_PROBLEM_LABEL"], expected_class="Problem",
                )

    def test_preflight_problem_resource_rejects_ambiguous_identity(self):
        common = MODULE["common"]
        duplicate = [
            {"id": "R9911001", "label": MODULE["CONTRIBUTION_PROBLEM_LABEL"]},
            {"id": "R9911002", "label": MODULE["CONTRIBUTION_PROBLEM_LABEL"]},
        ]
        with patch.object(common, "find_resources_by_exact_label", return_value=duplicate):
            with self.assertRaises(common.SafeFailure):
                MODULE["preflight_problem_resource"]("token")

    def test_preflight_contribution_resource_rejects_non_contribution_class(self):
        common = MODULE["common"]
        match = {"id": "R9911003", "label": MODULE["CONTRIBUTION_LABEL"]}
        with patch.object(common, "find_resources_by_exact_label", return_value=[match]):
            with patch.object(
                common, "verify_entity", side_effect=common.SafeFailure("wrong class")
            ):
                with self.assertRaises(common.SafeFailure):
                    MODULE["preflight_contribution_resource"]("token")

    def test_existing_contribution_graph_accepts_only_approved_description_and_problem(self):
        common = MODULE["common"]
        rows = [
            {
                "subject": {"id": "R9911003"},
                "predicate": {"id": "P14", "label": "description"},
                "object": {"id": "L9911001", "label": MODULE["CONTRIBUTION_DESCRIPTION"]},
            },
            {
                "subject": {"id": "R9911003"},
                "predicate": {"id": "P32", "label": "research problem"},
                "object": {"id": "R9911001", "label": MODULE["CONTRIBUTION_PROBLEM_LABEL"]},
            },
        ]
        with patch.object(common, "get_statements", return_value=rows):
            MODULE["inspect_existing_contribution_graph"](
                "token", "R9911003", "R9911001"
            )

    def test_existing_contribution_graph_rejects_unexpected_or_duplicate_edges(self):
        common = MODULE["common"]
        extra = [
            {
                "subject": {"id": "R9911003"},
                "predicate": {"id": "P14"},
                "object": {"id": "L9911001", "label": MODULE["CONTRIBUTION_DESCRIPTION"]},
            },
            {
                "subject": {"id": "R9911003"},
                "predicate": {"id": "P32"},
                "object": {"id": "R9911001"},
            },
            {
                "subject": {"id": "R9911003"},
                "predicate": {"id": "P15001"},
                "object": {"id": "R2001010"},
            },
        ]
        with patch.object(common, "get_statements", return_value=extra):
            with self.assertRaises(common.SafeFailure):
                MODULE["inspect_existing_contribution_graph"](
                    "token", "R9911003", "R9911001"
                )
        duplicate = [extra[0], extra[0]]
        with patch.object(common, "get_statements", return_value=duplicate):
            with self.assertRaises(common.SafeFailure):
                MODULE["inspect_existing_contribution_graph"](
                    "token", "R9911003", "R9911001"
                )

    def test_existing_paper_graph_accepts_the_exact_native_contribution_edge(self):
        common = MODULE["common"]
        rows = [
            {
                "subject": {"id": "R2001008"},
                "predicate": {"id": "P31", "label": "contribution"},
                "object": {"id": "R9911003", "label": MODULE["CONTRIBUTION_LABEL"]},
            }
        ]
        with patch.object(common, "get_statements", return_value=rows):
            MODULE["inspect_existing_paper_graph"](
                "token", "R2001008", "cites", set(), set(), "R2001010",
                "R9911003",
            )

    def test_existing_paper_graph_rejects_a_foreign_native_contribution_edge(self):
        common = MODULE["common"]
        rows = [
            {
                "subject": {"id": "R2001008"},
                "predicate": {"id": "P31", "label": "contribution"},
                "object": {"id": "R9911004", "label": "Unapproved contribution"},
            }
        ]
        with patch.object(common, "get_statements", return_value=rows):
            with self.assertRaises(common.SafeFailure):
                MODULE["inspect_existing_paper_graph"](
                    "token", "R2001008", "cites", set(), set(), "R2001010",
                    "R9911003",
                )

    def test_paper_api_must_expose_the_native_contribution(self):
        common = MODULE["common"]
        paper = {
            "id": "R2001008",
            "contributions": [{
                "id": "R9911003",
                "label": MODULE["CONTRIBUTION_LABEL"],
            }],
        }
        with patch.object(common, "get_json", return_value=paper):
            result = MODULE["verify_native_paper_contribution"](
                "token", "R2001008", "R9911003"
            )
        self.assertEqual(result["id"], "R2001008")
        with patch.object(
            common, "get_json",
            return_value={"id": "R2001008", "contributions": []},
        ):
            with self.assertRaises(common.SafeFailure):
                MODULE["verify_native_paper_contribution"](
                    "token", "R2001008", "R9911003"
                )

    def test_companion_mapping_is_a_separate_versioned_creative_work(self):
        self.assertEqual(MODULE["MAPPING_CLASS_ID"], "CreativeWork")
        self.assertEqual(MODULE["MAPPING_VERSION"], "0.3.1")
        self.assertEqual(
            MODULE["MAPPING_URL"],
            "https://vocab.danielberanek.cz/mappings/agentic-er-architecture/",
        )
        self.assertTrue(MODULE["MAPPING_JSONLD_URL"].endswith(".jsonld"))
        self.assertTrue(MODULE["MAPPING_TURTLE_URL"].endswith(".ttl"))
        self.assertEqual(MODULE["RELATED_TO_PREDICATE"], "P15001")

    def test_research_fields_include_ai_information_science_and_semantic_web(self):
        self.assertEqual(
            MODULE["RESEARCH_FIELDS"],
            [
                ("R133", "Artificial Intelligence"),
                ("R278", "Information Science"),
                ("R141823", "Semantic Web"),
            ],
        )

    def test_mapping_subject_selection_does_not_promote_all_120_nodes_to_concepts(self):
        self.assertEqual(len(MODULE["LOCAL_SUBJECTS"]), 7)
        mapping_description = MODULE["MAPPING_DESCRIPTION"]
        self.assertIn("120 local", mapping_description)
        self.assertIn("206 qualified", mapping_description)
        self.assertIn("does not modify the Reference Vocabulary", mapping_description)


if __name__ == "__main__":
    unittest.main()
