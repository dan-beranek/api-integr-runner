"""Tests for the ORKG Paper Contribution repair targets."""
from __future__ import annotations

import runpy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
MODULE = runpy.run_path(str(ROOT / "scripts/orkg_repair_paper_contributions.py"))


class PaperContributionRepairTests(unittest.TestCase):
    def setUp(self):
        self.targets = {item["paper_id"]: item for item in MODULE["TARGETS"]}

    def test_exact_three_paper_targets(self):
        self.assertEqual(
            set(self.targets),
            {"R2000482", "R2000463", "R2000524"},
        )

    def test_from_er_is_the_existing_paper_not_the_taxonomy_root(self):
        target = self.targets["R2000524"]
        self.assertEqual(
            target["title"],
            "From Entity Resolution Anomalies to Reconstruction Failure Modes: "
            "A Taxonomic Note Following Minimum Viable Digital Identity Optimization (DIO)",
        )
        self.assertNotEqual(target["paper_id"], "R2000526")
        self.assertEqual(
            target["contribution_label"],
            "Reconstruction Failure Modes Taxonomy: Diagnostic Refinement",
        )

    def test_from_er_contribution_reflects_the_published_taxonomy(self):
        target = self.targets["R2000524"]
        for phrase in (
            "Referential Reconstruction Failures",
            "Semantic Coherence Failures",
            "Temporal Reconstruction Failures",
            "Contextual Adequacy Failures",
            "Identity Collapse",
            "Semantic Vulnerability",
            "Semantic Robustness",
        ):
            self.assertIn(phrase, target["description"])
        self.assertIn("non-exclusive", target["problem"])
        self.assertIn("susceptibility to destabilization", target["problem"])

    def test_existing_mvdio_and_crisis_contributions_remain_unchanged(self):
        self.assertEqual(
            self.targets["R2000482"]["contribution_label"],
            "MVDIO: Adversarial Reduction and Semantic Field Dynamics",
        )
        self.assertEqual(
            self.targets["R2000463"]["contribution_label"],
            "Entity Resolution Crisis in Heterogeneous AI Environments",
        )

    def test_visibility_state_handling_is_conservative(self):
        source = Path(ROOT / "scripts/orkg_repair_paper_contributions.py").read_text(
            encoding="utf-8"
        )
        self.assertIn('if paper.get("visibility") not in {"UNLISTED", "DEFAULT"}:', source)
        self.assertIn('if visibility == "DEFAULT":', source)
        self.assertIn("SKIP_ALREADY_LISTED_WITHOUT_CONTRIBUTION", source)
        self.assertIn('if visibility != "UNLISTED":', source)


if __name__ == "__main__":
    unittest.main()
