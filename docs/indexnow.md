# IndexNow project dispatcher

## Scope

This dispatcher intentionally covers only these five project hostnames:

- concept.danielberanek.cz
- vocab.danielberanek.cz
- method.danielberanek.cz
- apps.danielberanek.cz
- mcp.danielberanek.cz

The WordPress root domain is excluded. Its existing WordPress IndexNow integration remains authoritative. No DNS or Cloudflare proxy changes are required.

## Verification keys

Each hostname has a distinct IndexNow key in `config/indexnow.json`. The same key must be published at the hostname's root as `/{KEY}.txt`, with the response body containing exactly the key. Keys are public ownership-verification tokens, not API credentials. The nested Agentic ER Planner shares the `apps.danielberanek.cz` host key.

## Discovery

For each host the runner reads the configured sitemap(s), robots file, LLM discovery documents, and explicit machine-readable discovery documents. It follows nested sitemap indexes, extracts same-host links from discovery documents, and normalises URLs to HTTPS, exact hostname, no query string, and no fragment.

Every candidate URL is fetched and checked for:
- HTTP 200 on the same hostname;
- explicit noindex response header or HTML meta directive;
- applicable wildcard robots.txt rules;
- host/path exclusions from configuration.

The sitemap, robots, LLM text files and technical discovery artifacts are themselves part of the candidate set, unless excluded. External links are never submitted to a project's IndexNow key.

The MCP transport endpoint `/mcp`, health endpoint `/healthz`, and homepage metadata manifest marked noindex are excluded. The public MCP Server Card remains eligible.

## Modes

- `full`: submits every currently available and indexable URL for each hostname.
- `changed`: submits new or content-changed URLs based on SHA-256 snapshots. If there is no prior state, it falls back to a full submission. Retired URLs are rechecked and submitted only after a 404/410 response.

The scheduled run is daily in changed mode. Manual full runs should first be performed as a dry run; then repeat with dry run disabled to submit. A successful IndexNow HTTP response acknowledges receipt only, not indexing.

## State and reporting

The URL state is stored in the GitHub Actions cache, not committed to the repository. Each run uploads a JSON report artifact with hostname-level counts, API statuses, and discovery diagnostics. Key values are never included in the report or logs. Dry runs do not update the cache state.

## Validation

Run locally:

```bash
python -m unittest discover -s tests -p test_indexnow_dispatch.py -v
python scripts/indexnow_dispatch.py --mode full --dry-run
```
