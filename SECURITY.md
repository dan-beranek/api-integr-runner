# Security policy

This is a private integration repository. Treat every credential, client identifier, prompt, and provider response as potentially sensitive.

## Rules

- Store provider credentials only in GitHub Actions Secrets or a future dedicated secrets manager.
- Never commit secrets, even temporarily.
- Never print environment variables, authorization headers, request objects containing credentials, or full exception objects that may embed headers.
- Never accept provider API keys as workflow inputs or dispatch payload fields.
- Never pass provider credentials to consumer repositories or third-party task submitters.
- Use minimal GitHub token permissions and pin third-party Actions to reviewed versions or full commit SHAs before production use.
- Do not trigger billable API calls in pull-request workflows.
- Validate and bound all caller-supplied inputs (provider, operation, prompt count, payload size, locale, and target market).
- Store only the minimum output needed for the task; establish client-specific retention before enabling durable storage.
- Redact prompts and response content from diagnostic logs unless explicitly required.

## Reporting

For a suspected credential exposure, revoke or rotate the affected credential at the provider first, then replace the GitHub secret. Do not include the exposed value in a report or issue.

## Workflow trust

Only trusted maintainers should be able to modify workflows that can access repository secrets. Review changes to .github/workflows/**, provider adapters, and dispatch/authentication code with particular care.
