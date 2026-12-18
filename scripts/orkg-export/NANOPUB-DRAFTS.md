# Offline Nanopublication draft builder

`build_nanopub_drafts.py.gz` is the byte-preserved, compressed source for the deterministic offline draft generator. The workflow restores it and verifies its decompressed SHA-256 before execution.

The builder accepts either the GitHub Actions artifact download directory (containing the export ZIP and `.sha256` sidecar) or the original artifact wrapper ZIP. It verifies the outer ZIP checksum and all 46 checksums inside the source export before parsing the canonical TriG dataset.

It creates 181 unsigned structural nanopublication drafts: 103 ORKG resource units, 42 vocabulary/crosswalk units, 30 DIO-MF identity units, 5 registry-record units, and one release/index unit. It maps all 662 ORKG statement records and all 456 source-node snapshots, preserving all 9,503 provenance triples and all 1,639 assertion triples from the non-provenance source graphs.

Draft identifiers are deterministic placeholders, not Trusty URIs. The generated TriG is structurally validated and round-trip checked, but is **not publishable** until signed and assigned Trusty URIs by the official Nanopublication client. The builder does not create keys, contact Nanopublication services, publish to the test network, or write to ORKG. No aggregate licence is inferred from the source package.
