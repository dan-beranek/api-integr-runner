# ORKG DIO/ODI interoperability export

The canonical v2.0.0 builder is stored gzip-compressed at `scripts/orkg-export/build_orkg_interop_export_v2.py.gz`. The workflow restores it at runtime and verifies the original source SHA-256 before execution. It downloads existing GitHub Actions artifacts, checks out two source repositories at fixed commits, builds RDF serializations, validates graph boundaries and source consistency, and uploads the resulting archive. It runs on pushes to the feature branch for validation and can also be started manually with `workflow_dispatch`.

No ORKG API credentials are used. No ORKG writes, external catalogue submissions, or publication actions are performed.

## Source pins

- ORKG audit: run 50264378650, artifact `orkg-dio-graph-audit`
- SKOS note publication result: run 50262359765, artifact `orkg-dio-odi-skos-note-publication-result`
- DIO-MF ORKG import result: run 49615405181, artifact `orkg-dio-mf-metric-graph-result`
- Reference Model: `2affca69eddbdcdda8d9b8612f53becb042dd878`
- DIO-MF: `4ce97b93df727e95aa44f843b8d4ef18656b2e20`

Do not replace the pinned builder with a newly written approximation. Its decompressed SHA-256 must remain `b59bded9b478401d6deef45c9289590aa1e74dc8d7593f552b5992f289017a47`.
