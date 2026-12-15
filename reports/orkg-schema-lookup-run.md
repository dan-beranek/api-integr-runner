# ORKG schema lookup

The read-only schema probe is implemented in
`.github/workflows/orkg-schema-read-only-lookup.yml`.

It queries ORKG class and predicate labels through the public API, checks
predicate `P17` by ID, and stores the complete response as a workflow
artifact. The probe performs GET requests only; it does not create or modify
ORKG entities.

The initial execution completed all nine requests without transport or API
errors. The detailed response is retained in the workflow artifact; a
follow-up run emits the response payload in the job log for direct review.

The probe was expanded to search generic metric, measurement, measure, and indicator classes and additional metric/method predicates.

Expanded term list is now included in the live API probe.

The probe now inspects candidate metric classes, class instances, and relevant predicate definitions by ID.

Predicate candidate statement-usage probes are included in the latest run.

The read-only probe now checks existing ORKG resources for all 12 DIO-MF metric labels and all 12 method labels to prevent duplicates in the proposed import.

The duplicate check now fetches full records for likely reusable method resources to validate labels, types, descriptions and provenance before assigning ORKG IDs in the import plan.

The final read-only preflight retrieves inbound/outbound statement context for candidate existing method resources before deciding reuse versus creation.


## Final method schema preflight

Workflow run [49424028897](https://github.com/dan-beranek/api-integr-runner/actions/runs/49424028897) completed successfully. It confirmed the existing generic class `Method` (ID `Method`) and found that:
- `P37523` (`Has method`) is contribution-to-method, with 92 observed statements;
- `P1005` (`method`) is also contribution-scoped;
- `P174441` (`uses_research_method`) has four observed uses, all literal objects, and no description.

Decision: reuse class `Method` for method resources; retain a dedicated, not-yet-created `uses method` predicate for Metric Specification → Method. Do not create a duplicate DIO-MF Method class or apply contribution-scoped predicates to metric specifications. The probe was read-only; no ORKG writes occurred.
