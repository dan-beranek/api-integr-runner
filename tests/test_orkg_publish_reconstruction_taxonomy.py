"""Static tests for the ORKG Reconstruction Failure Modes taxonomy."""
from __future__ import annotations
import runpy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
MODULE = runpy.run_path(str(ROOT / "scripts/orkg_publish_reconstruction_taxonomy.py"))

class ReconstructionTaxonomyTests(unittest.TestCase):
    def test_taxonomic_note_identity(self):
        self.assertEqual(MODULE["NOTE_DOI"], "10.5281/zenodo.23269323")
        self.assertEqual(MODULE["AUTHOR_ID"], "R2000438")

    def test_four_branches_and_seven_leaf_modes(self):
        branches = MODULE["BRANCHES"]
        self.assertEqual(len(branches), 4)
        self.assertEqual(sum(map(len, branches.values())), 8)
        self.assertEqual(branches["Referential Reconstruction Failures"],
                         ["Entity Substitution", "Merge Failure", "Split Failure", "Entity Omission"])
        self.assertEqual(branches["Semantic Coherence Failures"], ["Semantic Fragmentation"])
        self.assertEqual(branches["Temporal Reconstruction Failures"],
                         ["Temporal Discontinuity", "Temporal Misalignment"])
        self.assertEqual(branches["Contextual Adequacy Failures"], ["Contextual Displacement"])

    def test_robustness_properties_are_outside_failure_taxonomy(self):
        self.assertEqual(MODULE["ROBUSTNESS_CONCEPTS"], ["Semantic Vulnerability", "Semantic Robustness"])
        self.assertNotIn("Semantic Vulnerability",
                         [x for values in MODULE["BRANCHES"].values() for x in values])

    def test_original_four_anomalies_are_separate_from_failure_taxonomy(self):
        self.assertEqual(len(MODULE["ORIGINAL_ANOMALIES"]), 4)
        self.assertEqual(MODULE["ORIGINAL_ANOMALIES"], [
            "Identity Collapse", "Semantic Fragmentation", "Temporal Discontinuity", "Semantic Vulnerability"
        ])
        failure_modes = [x for xs in MODULE["BRANCHES"].values() for x in xs]
        self.assertNotIn("Identity Collapse", failure_modes)
        self.assertNotIn("Semantic Vulnerability", failure_modes)

    def test_no_retroactive_mvdio_citation(self):
        self.assertEqual(MODULE["MVDIO_TITLE"],
                         "Minimum Viable Digital Identity Optimization (DIO): From Adversarial Reduction to the Semantic Field Dynamics of Digital Identity")

if __name__ == "__main__":
    unittest.main()
