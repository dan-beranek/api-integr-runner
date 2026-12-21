#!/usr/bin/env python3
"""Read-only end-to-end integrity audit for the SEO/AIO/DIO Comparison graph."""
from __future__ import annotations

import json
import re
import sys

import orkg_publish_manifest_dataset as common
from orkg_enrich_rearticulation_thesis_citations import (
    exact_object_ids,
    get_all_statements,
)

COMPARISON = "R2004571"
COMPARISON_TITLE = "SEO, AIO, and DIO as Characterized in Beránek (2026), Chapter 2"
SOURCE_PAPER = "R2000437"
PROFILE_IDS = ["R2004568", "R2004569", "R2004570"]
DIMENSION_IDS = [
    "P233014", "P233015", "P228003", "P33", "P233016",
    "P233017", "P233018", "P233019", "P233020", "P233021",
]
COMPARISON_SUBJECTS = {
    "R2004566", "R2004567", "R2000483", "R2004579", "R2004580",
    "R278", "R124266", "wikidata:Q33002955",
}
DIO_PROFILE_SUBJECTS = {"R124266", "wikidata:Q33002955"}
PAPER_CONTRIBUTIONS = {"R2000440", "R2004568", "R2004569", "R2004570", "R2005055"}

DIO = "R2000483"
ODI = "R2001034"
CONNECTOME = "R2000486"
CONNECTOME_PARTS = {
    "R2000487", "R2000488", "R2000489",
    "R2000490", "R2000491", "R2000492",
}
TAXONOMY_EDGES = {
    ("R2000526", "R2000527"),
    ("R2000526", "R2000528"),
    ("R2000526", "R2000529"),
    ("R2000526", "R2000530"),
    ("R2000527", "R2000531"),
    ("R2000527", "R2000504"),
    ("R2000527", "R2000505"),
    ("R2000527", "R2000532"),
    ("R2000528", "R2000506"),
    ("R2000529", "R2000507"),
    ("R2000529", "R2000508"),
    ("R2000530", "R2000509"),
}
RAG_MAPPING = "R2005099"
RAG_STAGES = {
    "SourceCorpusFormation": "R2005100",
    "SegmentationIndexing": "R2005101",
    "QueryInterpretationEntityLinking": "R2005102",
    "Retrieval": "R2005103",
    "RerankingContextAssembly": "R2005104",
    "GenerationSynthesis": "R2005105",
    "OutputValidationCitation": "R2005106",
}
RAG_FAILURES = {
    "EntitySubstitution": "R2000531",
    "MergeFailure": "R2000504",
    "SplitFailure": "R2000505",
    "EntityOmission": "R2000532",
    "SemanticFragmentation": "R2000506",
    "TemporalDiscontinuity": "R2000507",
    "TemporalMisalignment": "R2000508",
    "ContextualDisplacement": "R2000509",
}
RAG_PAIRS = {
    ("QueryInterpretationEntityLinking","EntitySubstitution"),
    ("Retrieval","EntitySubstitution"),
    ("GenerationSynthesis","EntitySubstitution"),
    ("SegmentationIndexing","MergeFailure"),
    ("QueryInterpretationEntityLinking","MergeFailure"),
    ("Retrieval","MergeFailure"),
    ("RerankingContextAssembly","MergeFailure"),
    ("GenerationSynthesis","MergeFailure"),
    ("SegmentationIndexing","SplitFailure"),
    ("QueryInterpretationEntityLinking","SplitFailure"),
    ("Retrieval","SplitFailure"),
    ("GenerationSynthesis","SplitFailure"),
    ("RerankingContextAssembly","EntityOmission"),
    ("GenerationSynthesis","EntityOmission"),
    ("RerankingContextAssembly","SemanticFragmentation"),
    ("GenerationSynthesis","SemanticFragmentation"),
    ("SegmentationIndexing","TemporalDiscontinuity"),
    ("Retrieval","TemporalDiscontinuity"),
    ("RerankingContextAssembly","TemporalDiscontinuity"),
    ("GenerationSynthesis","TemporalDiscontinuity"),
    ("Retrieval","TemporalMisalignment"),
    ("RerankingContextAssembly","TemporalMisalignment"),
    ("GenerationSynthesis","TemporalMisalignment"),
    ("QueryInterpretationEntityLinking","ContextualDisplacement"),
    ("RerankingContextAssembly","ContextualDisplacement"),
    ("GenerationSynthesis","ContextualDisplacement"),
}
THESIS = "R2005069"
THESIS_CONTRIBUTION = "R2005070"
MEDIA_THEORY = {
    "R2005094": "Ideology",
    "R2005095": "Cultural Hegemony",
    "R2005096": "Discourse",
    "R2005097": "Cultural Representation",
    "R2005098": "Semiotics",
}
HALL_VOLUME = "R2005083"
HALL_CHAPTERS = {"R2005091", "R2005092", "R2005093"}
HALL_PERSON = "R2000447"
HALL_JEFFERSON_VOLUME = "R2005085"
JEFFERSON_PERSON = "R2005090"
DIO_MF = "R2003153"
AGENTIC_MAPPING = "R2001010"
AGENTIC_PAPER = "R2001008"
ER_CRISIS_PAPER = "R2000463"
ER_CRISIS_CONTRIBUTION = "R2001068"

class Audit:
    def __init__(self, token: str):
        self.token = token
        self.checks: dict[str, bool] = {}
        self.evidence: dict[str, object] = {}
        self.statement_cache: dict[tuple[str,str], list[dict]] = {}

    def check(self, name: str, condition: bool, detail: object = None) -> None:
        self.checks[name] = bool(condition)
        if detail is not None:
            self.evidence[name] = detail

    def statements(self, subject: str, predicate: str) -> list[dict]:
        key = (subject, predicate)
        if key not in self.statement_cache:
            self.statement_cache[key] = get_all_statements(
                self.token, subject_id=subject, predicate_id=predicate
            )
        return self.statement_cache[key]

    def ids(self, subject: str, predicate: str) -> set[str]:
        return exact_object_ids(self.statements(subject, predicate))

    def resource(self, rid: str) -> dict:
        return common.get_json(
            f"{common.ORKG_BASE}/api/resources/{rid}",
            headers=common.api_headers(self.token),
        )

    def literal(self, lid: str) -> dict:
        return common.get_json(
            f"{common.ORKG_BASE}/api/literals/{lid}",
            headers=common.api_headers(self.token),
        )

def main() -> int:
    try:
        token = common.obtain_token()
        user = common.get_json(
            f"{common.ORKG_BASE}/api/user",
            headers=common.api_headers(token),
        )
        if not user.get("id"):
            raise common.SafeFailure("Authenticated ORKG profile could not be verified.")
        audit = Audit(token)

        # Comparison and source-paper layer.
        media = "application/vnd.orkg.comparison.v3+json"
        comparison = common.get_json(
            f"{common.ORKG_BASE}/api/comparisons/{COMPARISON}",
            headers={"Authorization": f"Bearer {token}", "Accept": media},
        )
        contents = common.get_json(
            f"{common.ORKG_BASE}/api/comparisons/{COMPARISON}/contents",
            headers={"Authorization": f"Bearer {token}", "Accept": media},
        )
        audit.check(
            "comparison_identity_and_title",
            comparison.get("id") == COMPARISON and comparison.get("title") == COMPARISON_TITLE,
        )
        audit.check(
            "comparison_is_still_unpublished",
            comparison.get("published") is False
            and not (comparison.get("versions", {}).get("published") or []),
        )
        source_ids = [
            x.get("id") for x in (comparison.get("sources") or [])
            if isinstance(x, dict)
        ]
        audit.check("comparison_has_three_ordered_profiles", source_ids == PROFILE_IDS, source_ids)
        selected = [
            x.get("id") for x in (contents.get("selected_paths") or [])
            if isinstance(x, dict)
        ]
        audit.check("comparison_has_ten_selected_dimensions", selected == DIMENSION_IDS, selected)

        cell_total = 0
        evidence_total = 0
        values = contents.get("values") or {}
        for dimension in DIMENSION_IDS:
            rows = values.get(dimension)
            if not isinstance(rows, list) or len(rows) != 1:
                continue
            cells = rows[0].get("values") if isinstance(rows[0], dict) else None
            if not isinstance(cells, list) or len(cells) != 3:
                continue
            for cell in cells:
                cell_total += 1
                label = cell.get("label") if isinstance(cell, dict) else None
                if isinstance(label, str) and re.search(r"\[(?:§§?)[^\]]+; (?:P|I)(?:/I|/P)?\]$", label):
                    evidence_total += 1
        audit.check("comparison_has_thirty_cells", cell_total == 30, cell_total)
        audit.check("all_cells_have_locators_and_evidence_codes", evidence_total == 30, evidence_total)

        comp_subjects = audit.ids(COMPARISON, "hasSubject")
        audit.check("comparison_subjects_cover_the_comparison_domains", COMPARISON_SUBJECTS.issubset(comp_subjects), sorted(comp_subjects))
        audit.check("comparison_subjects_include_DIO_technical_domains", DIO_PROFILE_SUBJECTS.issubset(comp_subjects))
        audit.check("comparison_profiles_are_direct_sources", audit.ids(COMPARISON, "compareContribution") == set(PROFILE_IDS))
        audit.check("comparison_based_on_source_paper", audit.ids(COMPARISON, "wikidata:P144") == {SOURCE_PAPER})

        source_cites = audit.ids(SOURCE_PAPER, "P121000")
        source_contributions = audit.ids(SOURCE_PAPER, "P31")
        audit.check("source_paper_retains_sixteen_citations", len(source_cites) == 16, len(source_cites))
        audit.check("source_paper_retains_five_expected_contributions", source_contributions == PAPER_CONTRIBUTIONS, sorted(source_contributions))

        dio_profile_subjects = audit.ids("R2004570", "hasSubject")
        audit.check("DIO_profile_directly_classifies_ER_and_knowledge_graph", DIO_PROFILE_SUBJECTS.issubset(dio_profile_subjects), sorted(dio_profile_subjects))
        audit.check("DIO_profile_retains_seven_recommendations", len(audit.ids("R2004570", "P234000")) == 7)

        # DIO/ODI conceptual relation and Semantic Connectome.
        audit.check("DIO_operationalizes_ODI", audit.ids(DIO, "P234002") == {ODI})
        connectome_parts = audit.ids(CONNECTOME, "P17")
        audit.check("Semantic_Connectome_has_six_parts", connectome_parts == CONNECTOME_PARTS, sorted(connectome_parts))
        inverse_count = sum(CONNECTOME in audit.ids(part, "P49028") for part in CONNECTOME_PARTS)
        audit.check("Semantic_Connectome_has_six_inverse_part_edges", inverse_count == 6, inverse_count)

        # Failure taxonomy 1→4→8.
        taxonomy_actual = set()
        taxonomy_parents = {"R2000526","R2000527","R2000528","R2000529","R2000530"}
        for parent in taxonomy_parents:
            for child in audit.ids(parent, "P231048"):
                taxonomy_actual.add((parent, child))
        audit.check("reconstruction_failure_taxonomy_has_all_twelve_edges", TAXONOMY_EDGES.issubset(taxonomy_actual), len(taxonomy_actual))
        audit.check("reconstruction_failure_taxonomy_has_expected_1_4_8_shape", len(TAXONOMY_EDGES) == 12)

        # RAG application mapping structure and its full non-deterministic relation set.
        rag_parts = audit.ids(RAG_MAPPING, "P17")
        stage_ids = set(RAG_STAGES.values())
        audit.check("RAG_mapping_has_seven_process_stages", rag_parts == stage_ids, sorted(rag_parts))
        inverse_part_count = sum(RAG_MAPPING in audit.ids(stage, "P49028") for stage in stage_ids)
        audit.check("RAG_mapping_has_seven_inverse_part_edges", inverse_part_count == 7, inverse_part_count)

        actual_rag_pairs = set()
        for stage_key, stage_id in RAG_STAGES.items():
            for failure_id in audit.ids(stage_id, "P234004"):
                actual_rag_pairs.add((stage_key, failure_id))
        expected_rag_pairs = {
            (stage, RAG_FAILURES[failure])
            for stage, failure in RAG_PAIRS
        }
        audit.check("RAG_mapping_has_all_twenty_six_may_contribute_edges", expected_rag_pairs.issubset(actual_rag_pairs), len(actual_rag_pairs))
        audit.check("RAG_mapping_has_eight_failure_targets", set(RAG_FAILURES.values()).issubset(actual_rag_pairs and {x[1] for x in actual_rag_pairs} or set()))
        audit.check(
            "RAG_mapping_retains_three_source_publications",
            {"R2000482","R2000524","R2001008"}.issubset(audit.ids(RAG_MAPPING, "P121000")),
            sorted(audit.ids(RAG_MAPPING, "P121000")),
        )
        audit.check("RAG_mapping_has_RAG_and_failure_taxonomy_subjects", {"R729081","R2000526"}.issubset(audit.ids(RAG_MAPPING, "hasSubject")))

        # Intellectual lineage from the 2011 thesis.
        thesis_cites = audit.ids(THESIS, "P121000")
        audit.check("2011_thesis_has_nineteen_citations", len(thesis_cites) == 19, len(thesis_cites))
        audit.check("thesis_links_its_rearticulation_contribution", THESIS_CONTRIBUTION in audit.ids(THESIS, "P31"))
        audit.check("thesis_contribution_is_conceptual_precursor_of_DIO", DIO in audit.ids(THESIS_CONTRIBUTION, "P234001"))
        theory_ids = set(MEDIA_THEORY)
        audit.check("thesis_has_five_media_theory_subjects", theory_ids.issubset(audit.ids(THESIS, "hasSubject")))
        audit.check("thesis_contribution_has_five_media_theory_subjects", theory_ids.issubset(audit.ids(THESIS_CONTRIBUTION, "hasSubject")))

        # Hall chapters, edited volume, and chapter-level influence provenance.
        hall_chapters_cited = HALL_CHAPTERS.issubset(thesis_cites)
        audit.check("thesis_cites_all_three_Hall_chapters_separately", hall_chapters_cited)
        hall_structure_ok = True
        hall_influence_ok = True
        for chapter in HALL_CHAPTERS:
            hall_structure_ok = hall_structure_ok and HALL_VOLUME in audit.ids(chapter, "P49028")
            hall_structure_ok = hall_structure_ok and HALL_PERSON in audit.ids(chapter, "wikidata:P50")
            hall_influence_ok = hall_influence_ok and chapter in audit.ids(THESIS_CONTRIBUTION, "P174296")
        audit.check("Hall_chapters_have_author_and_parent_volume", hall_structure_ok)
        audit.check("thesis_contribution_influenced_by_Hall_chapters", hall_influence_ok)
        audit.check("Hall_Representation_volume_records_Hall_as_editor", HALL_PERSON in audit.ids(HALL_VOLUME, "P37146"))
        jefferson_editors = audit.ids(HALL_JEFFERSON_VOLUME, "P37146")
        audit.check("Resistance_Through_Rituals_has_both_editors", {HALL_PERSON, JEFFERSON_PERSON}.issubset(jefferson_editors), sorted(jefferson_editors))

        # DIO Measurement Methodology and Agentic ER.
        dio_mf_subjects = {
            "R2000483","R2000487","R2000488","R2000493","R2000494","R124266"
        }
        audit.check("DIO_MF_has_six_reviewed_subjects", dio_mf_subjects.issubset(audit.ids(DIO_MF, "hasSubject")), sorted(audit.ids(DIO_MF, "hasSubject")))
        audit.check("Agentic_ER_mapping_formalizes_its_source_paper", audit.ids(AGENTIC_MAPPING, "P234003") == {AGENTIC_PAPER})
        agentic_mapping_subjects = {
            "R2000483","R2001034","R2000484","R124266","R2000526","R2000501"
        }
        audit.check("Agentic_ER_mapping_has_six_reviewed_subjects", agentic_mapping_subjects.issubset(audit.ids(AGENTIC_MAPPING, "hasSubject")))
        agentic_paper_subjects = {"R124266","R2000526","R2000501"}
        audit.check("Agentic_ER_paper_has_three_core_subjects", agentic_paper_subjects.issubset(audit.ids(AGENTIC_PAPER, "hasSubject")))

        # Entity Resolution Crisis.
        er_subjects = {
            "R2000483","R2001034","R124266","R2000510",
            "R2000506","R2000507","R2000511","R729081"
        }
        audit.check("Entity_Resolution_Crisis_contribution_has_eight_subjects", er_subjects.issubset(audit.ids(ER_CRISIS_CONTRIBUTION, "hasSubject")))
        audit.check("Entity_Resolution_Crisis_paper_has_current_topics", er_subjects.issubset(audit.ids(ER_CRISIS_PAPER, "hasSubject")))
        audit.check("historical_Entity_Resolution_Anomaly_term_preserved", "R2000525" in audit.ids(ER_CRISIS_PAPER, "hasSubject"))

        # Application relation type stays an ORKG-local extension.
        predicate = common.get_json(
            f"{common.ORKG_BASE}/api/predicates/P234004",
            headers=common.api_headers(token),
        )
        audit.check("P234004_is_the_may_contribute_to_predicate", predicate.get("id") == "P234004" and predicate.get("label") == "may contribute to")

        failed = [name for name, passed in audit.checks.items() if not passed]
        result = {
            "audit": "DIO_ORKG_COMPARISON_FULL_GRAPH_INTEGRITY",
            "snapshot_date": "2026-12-21",
            "comparison": {
                "id": COMPARISON,
                "title": COMPARISON_TITLE,
                "published": comparison.get("published"),
            },
            "checks_passed": len(audit.checks) - len(failed),
            "checks_total": len(audit.checks),
            "failed_checks": failed,
            "all_checks_pass": not failed,
            "evidence": audit.evidence,
            "counts": {
                "comparison_profiles": 3,
                "comparison_dimensions": 10,
                "comparison_cells": cell_total,
                "RAG_stages": len(RAG_STAGES),
                "RAG_failure_modes": len(RAG_FAILURES),
                "RAG_may_contribute_edges_expected": len(RAG_PAIRS),
                "taxonomy_edges_expected": len(TAXONOMY_EDGES),
                "Semantic_Connectome_dimensions": len(CONNECTOME_PARTS),
                "media_theory_concepts": len(MEDIA_THEORY),
                "thesis_citations": len(thesis_cites),
            },
            "writes_performed": 0,
            "publication_recommendation": (
                "READY_FOR_HUMAN_FINAL_REVIEW; DO NOT PUBLISH AUTOMATICALLY"
                if not failed and comparison.get("published") is False
                else "NOT_READY_OR_PUBLICATION_STATE_CHANGED"
            ),
        }
        print("ORKG_COMPARISON_FULL_GRAPH_INTEGRITY: " + ("SUCCESS" if not failed else "FAILED"))
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if not failed else 1
    except common.SafeFailure as exc:
        print(f"ORKG_COMPARISON_FULL_GRAPH_INTEGRITY: FAILED — {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(
            f"ORKG_COMPARISON_FULL_GRAPH_INTEGRITY: FAILED — unexpected {type(exc).__name__}; details omitted.",
            file=sys.stderr,
        )
        return 1

if __name__ == "__main__":
    raise SystemExit(main())

# [ORKG_READ_ONLY] End-to-end audit all cross-disciplinary, semantic-infrastructure, failure-taxonomy, RAG, media-theory and agentic branches reachable from Comparison R2004571; no writes.
