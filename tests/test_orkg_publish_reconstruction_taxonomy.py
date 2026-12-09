"""Static tests for the ORKG Reconstruction Failure Mode taxonomy."""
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

    def test_four_branches_and_eight_leaf_modes(self):
        branches = MODULE["BRANCHES"]
        self.assertEqual(len(branches), 4)
        self.assertEqual(sum(map(len, branches.values())), 8)
        self.assertEqual(branches["Referential Reconstruction Failure"],
                         ["Entity Substitution", "Merge Failure", "Split Failure", "Entity Omission"])
        self.assertEqual(branches["Semantic Coherence Failure"], ["Semantic Fragmentation"])
        self.assertEqual(branches["Temporal Reconstruction Failure"],
                         ["Temporal Discontinuity", "Temporal Misalignment"])
        self.assertEqual(branches["Contextual Adequacy Failure"], ["Contextual Displacement"])

    def test_all_taxonomy_concepts_use_canonical_vocabulary_uris(self):
        uris = MODULE["CONCEPT_URIS"]
        self.assertEqual(uris["Reconstruction Failure Mode"],
                         "https://vocab.danielberanek.cz/dio-odi/#ReconstructionFailureMode")
        self.assertEqual(uris["Entity Substitution"],
                         "https://vocab.danielberanek.cz/dio-odi/#EntitySubstitution")
        self.assertEqual(uris["Entity Resolution Anomaly"],
                         "https://vocab.danielberanek.cz/dio-odi/#EntityResolutionAnomaly")
        self.assertTrue(all(uri.startswith(MODULE["VOCAB_NAMESPACE"]) for uri in uris.values()))

    def test_robustness_properties_are_outside_failure_taxonomy(self):
        self.assertEqual(MODULE["ROBUSTNESS_CONCEPTS"], ["Semantic Vulnerability", "Semantic Robustness"])
        self.assertNotIn("Semantic Vulnerability",
                         [x for values in MODULE["BRANCHES"].values() for x in values])
        self.assertNotIn("Semantic Robustness",
                         [x for values in MODULE["BRANCHES"].values() for x in values])

    def test_historical_anomaly_is_not_a_taxonomic_parent(self):
        self.assertEqual(MODULE["HISTORICAL_ANOMALY"], "Entity Resolution Anomaly")
        self.assertNotIn(MODULE["HISTORICAL_ANOMALY"], MODULE["BRANCHES"])
        self.assertNotIn(MODULE["HISTORICAL_ANOMALY"],
                         [x for values in MODULE["BRANCHES"].values() for x in values])
        self.assertNotIn("Identity Collapse",
                         [x for values in MODULE["BRANCHES"].values() for x in values])

    def test_no_retroactive_mvdio_citation(self):
        self.assertEqual(MODULE["MVDIO_TITLE"],
                         "Minimum Viable Digital Identity Optimization (DIO): From Adversarial Reduction to the Semantic Field Dynamics of Digital Identity")


if __name__ == "__main__":
    unittest.main()
