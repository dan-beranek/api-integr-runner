# ORKG Taxonomic Note Paper

This manual workflow completes the existing ORKG Paper record for the Taxonomic Note. It does not create a second Paper and does not create new vocabulary concepts.

- Paper: R2000524
- DOI: 10.5281/zenodo.23269323
- Published: 2026-10-09
- Existing author: Daniel Beránek (R2000438)
- Existing research fields: Information Science (R278) and Semantic Web (R141823)

## Source metadata preflight

The publisher checks the current DataCite record before writing to ORKG. It requires the corrected relations:

| Related work | DataCite relation | ORKG representation |
|---|---|---|
| Crisis of Entity Resolution, DOI 10.5281/zenodo.22257503 | IsDerivedFrom and References | based on and cites |
| MVDIO, DOI 10.5281/zenodo.23226205 | IsDerivedFrom and References | based on and cites |
| Manifest Dataset, DOI 10.5281/zenodo.21610934 | References only | cites |

The Manifest is not part of the Taxonomic Note and is not declared as a derivation source.

## ORKG graph

The publisher adds or verifies:

- Publication date: 2026-10-09.
- Three bibliographic references: Manifest Dataset R2000442, Crisis Paper R2000463, and MVDIO Paper R2000482.
- Two derivation/source relations: based on Crisis Paper R2000463 and MVDIO Paper R2000482.
- Seventeen has subject relations: the thirteen nodes of the Reconstruction Failure Mode taxonomy plus Entity Resolution Anomaly, Identity Collapse, Semantic Vulnerability, and Semantic Robustness.
- Existing DOI identifiers, landing-page URL, author, and research fields are retained and verified.

The ORKG predicate based on (wikidata:P144) represents the DataCite IsDerivedFrom relation. The separate cites relation retains the explicit bibliographic relationship.

## Legacy statement correction

The first production attempt created five statements using ORKG predicate P0 (addresses), whose definition is a physical address. These statements point to Entity Resolution Anomaly, Identity Collapse, Reconstruction Failure Mode, Semantic Vulnerability, and Semantic Robustness.

The publisher changes those five known statements in place to has subject (hasSubject). It does not delete the statements or recreate their targets. Preflight permits a partial migration so that an interrupted PUT batch can be resumed safely. Unexpected P0 edges, duplicate triples, conflicting targets, or a wrong Paper identity stop the workflow before mutation.

## Vocabulary checks

Before the first ORKG write, the publisher:

1. Confirms the DataCite DOI, title, author, issue date, and corrected relation types.
2. Confirms TIB Terminology Service has loaded the DIO/ODI Reference Vocabulary.
3. Verifies all seventeen subject IRIs, labels, preferred labels, scheme membership, source provenance, and non-obsolete status in TIB.
4. Verifies the twelve explicit broader/narrower hierarchy edges from the TIB annotations. It does not rely on TIB summary flags is_root or has_children.
5. Verifies each existing ORKG concept resource by canonical URI, label, and concept class.

## Execution

The workflow is manual by design. After merging this change, run the workflow named ORKG Publish Taxonomic Note from GitHub Actions. The publisher is idempotent for the expected graph and verifies each final statement by read-back. If a run fails after the first write, inspect R2000524 before retrying.
