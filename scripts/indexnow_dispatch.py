#!/usr/bin/env python3
"""Discover project URLs and notify IndexNow once per verified hostname."""
from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import hashlib
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

USER_AGENT = "DIO-ODI-IndexNow/1.0 (+https://vocab.danielberanek.cz/)"
MAX_DOCUMENT_BYTES = 8 * 1024 * 1024
MAX_INDEXNOW_BATCH = 10_000
ABSOLUTE_URL_RE = re.compile(r"https?://[^\s<>\"' )\]}]+", re.IGNORECASE)
MARKDOWN_LINK_RE = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
HTML_LINK_RE = re.compile(r"""(?:href|src|content)\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
NOINDEX_RE = re.compile(
    r"<meta\b[^>]*(?:name|property)\s*=\s*['\"](?:robots|bingbot|yandex)['\"][^>]*"
    r"content\s*=\s*['\"][^'\"]*noindex",
    re.IGNORECASE,
)


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def normalise_url(raw: str, host: str, base_url: str | None = None) -> str | None:
    if not isinstance(raw, str):
        return None
    value = raw.strip().strip("<>").rstrip(".,;:!?")
    if not value or value.startswith(("mailto:", "tel:", "javascript:", "data:")):
        return None
    try:
        absolute = urllib.parse.urljoin(base_url or f"https://{host}/", value)
        parsed = urllib.parse.urlsplit(absolute)
        if parsed.scheme.lower() != "https" or not parsed.hostname:
            return None
        if parsed.hostname.lower() != host.lower():
            return None
        if parsed.username or parsed.password or parsed.port not in (None, 443):
            return None
        return urllib.parse.urlunsplit(("https", host.lower(), parsed.path or "/", "", ""))
    except (ValueError, TypeError):
        return None


def extract_same_host_urls(text: str, host: str, base_url: str) -> set[str]:
    found: set[str] = set()
    for match in ABSOLUTE_URL_RE.findall(text):
        url = normalise_url(match, host, base_url)
        if url:
            found.add(url)
    for pattern in (MARKDOWN_LINK_RE, HTML_LINK_RE):
        for match in pattern.findall(text):
            candidate = match.strip()
            if candidate.startswith(("http://", "https://", "//", "/", "./", "../")):
                url = normalise_url(candidate, host, base_url)
                if url:
                    found.add(url)
    return found


def parse_sitemap(text: str, host: str, sitemap_url: str) -> tuple[set[str], set[str]]:
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ValueError(f"Invalid XML sitemap at {sitemap_url}: {exc}") from exc
    root_name = root.tag.rsplit("}", 1)[-1].lower()
    target = set()
    nested = set()
    for element in root.iter():
        if element.tag.rsplit("}", 1)[-1].lower() == "loc" and element.text:
            value = normalise_url(element.text, host, sitemap_url)
            if value:
                (nested if root_name == "sitemapindex" else target).add(value)
    return target, nested


def read_response(url: str, timeout: int, headers: dict[str, str] | None = None) -> dict[str, Any]:
    request_headers = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    if headers:
        request_headers.update(headers)
    request = urllib.request.Request(url, headers=request_headers, method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            status = response.status
            final_url = response.geturl()
            response_headers = dict(response.headers.items())
            body = response.read(MAX_DOCUMENT_BYTES + 1)
    except urllib.error.HTTPError as error:
        status = error.code
        final_url = error.geturl()
        response_headers = dict(error.headers.items()) if error.headers else {}
        body = error.read(MAX_DOCUMENT_BYTES + 1)
    except (urllib.error.URLError, TimeoutError, OSError) as error:
        return {"status": 0, "url": url, "final_url": url, "headers": {}, "body": b"", "error": str(error)}
    if len(body) > MAX_DOCUMENT_BYTES:
        return {"status": status, "url": url, "final_url": final_url, "headers": response_headers, "body": b"", "error": "response exceeds size limit"}
    return {"status": status, "url": url, "final_url": final_url, "headers": response_headers, "body": body, "error": None}


def decode_body(response: dict[str, Any]) -> str:
    content_type = response["headers"].get("Content-Type", "")
    match = re.search(r"charset=([\w.-]+)", content_type, re.IGNORECASE)
    encoding = match.group(1) if match else "utf-8"
    try:
        return response["body"].decode(encoding, errors="replace")
    except LookupError:
        return response["body"].decode("utf-8", errors="replace")


def response_is_same_host(response: dict[str, Any], host: str) -> bool:
    try:
        return urllib.parse.urlsplit(response["final_url"]).hostname == host
    except ValueError:
        return False


def is_noindex(response: dict[str, Any], text: str) -> bool:
    if re.search(r"\bnoindex\b", response["headers"].get("X-Robots-Tag", ""), re.IGNORECASE):
        return True
    content_type = response["headers"].get("Content-Type", "")
    return "html" in content_type.lower() and bool(NOINDEX_RE.search(text))


def robots_disallows(url: str, host: str, robots_text: str) -> bool:
    parsed = urllib.parse.urlsplit(url)
    if parsed.hostname != host:
        return True
    current_agents: list[str] = []
    group_has_rules = False
    wildcard_rules: list[tuple[str, str]] = []
    for raw_line in robots_text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue
        if ":" not in line:
            current_agents, group_has_rules = [], False
            continue
        name, value = (part.strip() for part in line.split(":", 1))
        name = name.lower()
        if name == "user-agent":
            if group_has_rules:
                current_agents = []
                group_has_rules = False
            current_agents.append(value.lower())
        elif name in {"allow", "disallow"} and current_agents:
            group_has_rules = True
            if "*" in current_agents and value:
                wildcard_rules.append((name, value))
    path = parsed.path or "/"
    matches = [(len(rule), directive) for directive, rule in wildcard_rules if path.startswith(rule)]
    if not matches:
        return False
    longest = max(length for length, _ in matches)
    return not any(directive == "allow" for length, directive in matches if length == longest)


def fetch_document_cached(url: str, timeout: int, previous: dict[str, Any] | None = None, force: bool = False) -> dict[str, Any]:
    conditional: dict[str, str] = {}
    if previous and not force:
        if previous.get("etag"):
            conditional["If-None-Match"] = previous["etag"]
        if previous.get("last_modified"):
            conditional["If-Modified-Since"] = previous["last_modified"]
    response = read_response(url, timeout, conditional)
    if response["status"] == 304 and previous:
        return {**response, "sha256": previous.get("sha256"), "etag": previous.get("etag"),
                "last_modified": previous.get("last_modified"), "not_modified": True, "text": None}
    text = decode_body(response)
    response.update({
        "sha256": hashlib.sha256(response["body"]).hexdigest() if response["status"] == 200 else None,
        "etag": response["headers"].get("ETag"),
        "last_modified": response["headers"].get("Last-Modified"),
        "not_modified": False,
        "text": text,
    })
    return response


def discover_host(host_config: dict[str, Any], timeout: int) -> tuple[set[str], dict[str, dict[str, Any]], list[dict[str, Any]]]:
    host = host_config["host"].lower()
    source_urls: set[str] = set()
    for item in host_config.get("sitemaps", []) + host_config.get("discovery_urls", []):
        url = normalise_url(item, host)
        if url:
            source_urls.add(url)
    candidate_urls = set(source_urls)
    for item in host_config.get("additional_urls", []):
        url = normalise_url(item, host)
        if url:
            candidate_urls.add(url)
    cache: dict[str, dict[str, Any]] = {}
    diagnostics: list[dict[str, Any]] = []
    queue = list(sorted(source_urls))
    visited: set[str] = set()
    while queue:
        batch = [url for url in queue if url not in visited]
        queue = []
        if not batch:
            break
        visited.update(batch)
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(8, len(batch))) as pool:
            responses = list(pool.map(lambda url: (url, read_response(url, timeout)), batch))
        for url, response in responses:
            if response["status"] != 200 or not response_is_same_host(response, host):
                diagnostics.append({"url": url, "status": response["status"], "result": "discovery_source_unavailable", "error": response.get("error")})
                continue
            text = decode_body(response)
            response["text"] = text
            response["sha256"] = hashlib.sha256(response["body"]).hexdigest()
            response["etag"] = response["headers"].get("ETag")
            response["last_modified"] = response["headers"].get("Last-Modified")
            cache[url] = response
            if url.endswith("/sitemap.xml") or "xml" in response["headers"].get("Content-Type", "").lower():
                try:
                    pages, nested = parse_sitemap(text, host, url)
                    candidate_urls.update(pages)
                    queue.extend(sorted(nested - visited))
                except ValueError as exc:
                    diagnostics.append({"url": url, "status": 200, "result": "invalid_sitemap", "error": str(exc)})
            elif url.endswith("/robots.txt"):
                for line in text.splitlines():
                    if line.lower().startswith(("sitemap:", "agentmap:")):
                        linked = normalise_url(line.split(":", 1)[1].strip(), host, url)
                        if linked:
                            candidate_urls.add(linked)
                            if line.lower().startswith("sitemap:") and linked not in visited:
                                queue.append(linked)
            else:
                candidate_urls.update(extract_same_host_urls(text, host, url))
    return candidate_urls, cache, diagnostics


def post_indexnow(host: str, key: str, key_location: str, urls: list[str], timeout: int, dry_run: bool) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    if not urls:
        return results
    key_response = read_response(key_location, timeout)
    key_is_valid = (
        key_response["status"] == 200
        and response_is_same_host(key_response, host)
        and decode_body(key_response).strip() == key
    )
    if not key_is_valid:
        return [{
            "status": "KEY_FILE_NOT_VERIFIED",
            "accepted": False,
            "url_count": 0,
            "message": f"Expected a same-host HTTP 200 key file containing the configured key; received HTTP {key_response['status']}.",
        }]
    if dry_run:
        return [{"status": "DRY_RUN_KEY_VERIFIED", "accepted": True, "url_count": len(urls)}]
    endpoint = "https://api.indexnow.org/indexnow"
    for start in range(0, len(urls), MAX_INDEXNOW_BATCH):
        batch = urls[start:start + MAX_INDEXNOW_BATCH]
        if dry_run:
            results.append({"status": "DRY_RUN", "url_count": len(batch), "first_url": batch[0] if batch else None})
            continue
        payload = json.dumps({"host": host, "key": key, "keyLocation": key_location, "urlList": batch}).encode("utf-8")
        request = urllib.request.Request(endpoint, data=payload, method="POST", headers={
            "User-Agent": USER_AGENT, "Content-Type": "application/json; charset=utf-8", "Accept": "application/json, text/plain, */*"
        })
        response_status, response_text = 0, ""
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=timeout) as response:
                    response_status = response.status
                    response_text = response.read(2048).decode("utf-8", errors="replace")
                break
            except urllib.error.HTTPError as error:
                response_status = error.code
                response_text = error.read(2048).decode("utf-8", errors="replace")
            except (urllib.error.URLError, TimeoutError, OSError) as error:
                response_status, response_text = 0, str(error)
            if response_status not in {0, 429, 500, 502, 503, 504} or attempt == 2:
                break
            time.sleep(2 ** attempt)
        accepted = response_status in {200, 202}
        results.append({"status": response_status, "accepted": accepted, "url_count": len(batch), "message": response_text[:500]})
        if not accepted:
            break
    return results


def process_host(host_config: dict[str, Any], previous_state: dict[str, Any], mode: str, timeout: int, dry_run: bool) -> tuple[dict[str, Any], dict[str, Any]]:
    host = host_config["host"].lower()
    key = host_config["key"]
    key_location = f"https://{host}/{key}.txt"
    discovered, discovery_cache, diagnostics = discover_host(host_config, timeout)
    previous_for_host = previous_state.get("urls", {})
    effective_mode = mode if mode != "changed" or previous_state.get("initialized") else "full"
    excluded_paths = set(host_config.get("excluded_paths", []))
    robots_text = next((response.get("text", "") for url, response in discovery_cache.items() if url.endswith("/robots.txt")), "")
    current_state: dict[str, Any] = {}
    to_submit: dict[str, dict[str, Any]] = {}

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        futures = {
            pool.submit(fetch_document_cached, url, timeout, previous_for_host.get(url), effective_mode == "full"): url
            for url in sorted(discovered)
        }
        for future in concurrent.futures.as_completed(futures):
            url = futures[future]
            response = future.result()
            status = response["status"]
            path = urllib.parse.urlsplit(url).path or "/"
            if path in excluded_paths:
                diagnostics.append({"url": url, "status": status, "result": "excluded_by_config"})
                continue
            if status == 304 and response.get("sha256"):
                old = previous_for_host.get(url, {})
                current_state[url] = {
                    "sha256": response["sha256"], "etag": response.get("etag") or old.get("etag"),
                    "last_modified": response.get("last_modified") or old.get("last_modified"), "status": 200
                }
                continue
            if status == 200 and response_is_same_host(response, host):
                body_text = response.get("text", "")
                if is_noindex(response, body_text):
                    diagnostics.append({"url": url, "status": 200, "result": "excluded_noindex"})
                    continue
                if robots_text and robots_disallows(url, host, robots_text):
                    diagnostics.append({"url": url, "status": 200, "result": "excluded_robots"})
                    continue
                record = {
                    "sha256": response["sha256"], "etag": response.get("etag"),
                    "last_modified": response.get("last_modified"), "status": 200
                }
                current_state[url] = record
                old = previous_for_host.get(url)
                if effective_mode == "full" or not old or old.get("sha256") != record["sha256"]:
                    to_submit[url] = record
            elif status in {404, 410}:
                if url in previous_for_host:
                    to_submit[url] = {"status": status}
                diagnostics.append({"url": url, "status": status, "result": "not_found"})
            else:
                if url in previous_for_host:
                    current_state[url] = previous_for_host[url]
                diagnostics.append({"url": url, "status": status, "result": "fetch_failed", "error": response.get("error")})

    discovered_set = set(discovered)
    retired = sorted(set(previous_for_host) - discovered_set)
    for url in retired:
        response = read_response(url, timeout)
        if response["status"] in {404, 410}:
            to_submit[url] = {"status": response["status"]}
            diagnostics.append({"url": url, "status": response["status"], "result": "removed_from_site"})
        elif response["status"] == 200 and response_is_same_host(response, host):
            current_state[url] = previous_for_host[url]

    urls_to_submit = sorted(to_submit)
    submissions = post_indexnow(host, key, key_location, urls_to_submit, timeout, dry_run)
    failed = any(not item.get("accepted", item.get("status") == "DRY_RUN") for item in submissions)
    submission_failed = any(not item.get("accepted", False) for item in submissions)
    if submission_failed:
        # Keep previous hashes for unaccepted submissions so the next run retries
        # them instead of silently treating them as already notified.
        for url in urls_to_submit:
            if url in previous_for_host:
                current_state[url] = previous_for_host[url]
            else:
                current_state.pop(url, None)
    report = {
        "host": host, "mode": effective_mode, "discovered_url_count": len(discovered),
        "indexable_or_removed_url_count": len(to_submit), "submitted_url_count": len(urls_to_submit),
        "submission_results": submissions, "diagnostics": diagnostics,
        "submitted_urls": urls_to_submit if dry_run else [], "success": not failed,
    }
    return report, {"initialized": True, "urls": current_state}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("config/indexnow.json"))
    parser.add_argument("--state-file", type=Path, default=Path(".cache/indexnow-state.json"))
    parser.add_argument("--report-file", type=Path, default=Path(".cache/indexnow-report.json"))
    parser.add_argument("--mode", choices=("full", "changed"), default="changed")
    parser.add_argument("--timeout", type=int, default=25)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    try:
        config = json.loads(args.config.read_text(encoding="utf-8"))
        hosts = config["hosts"]
        if not isinstance(hosts, list) or not hosts:
            raise ValueError("config must contain a non-empty hosts array")
        state = json.loads(args.state_file.read_text(encoding="utf-8")) if args.state_file.exists() else {}
        previous_urls = state.get("urls", {})
        reports, next_urls = [], {}
        all_ok = True
        for host_config in hosts:
            host, key = host_config["host"].lower(), host_config["key"]
            if not re.fullmatch(r"[a-z0-9-]{8,128}", key):
                raise ValueError(f"{host}: invalid IndexNow key format")
            previous = {
                "initialized": bool(state.get("initialized")),
                "urls": {url: item for url, item in previous_urls.items() if urllib.parse.urlsplit(url).hostname == host},
            }
            report, host_state = process_host(host_config, previous, args.mode, args.timeout, args.dry_run)
            reports.append(report)
            next_urls.update(host_state["urls"])
            if not report["success"]:
                all_ok = False
            print(f"{host}: discovered={report['discovered_url_count']} submitted={report['submitted_url_count']} mode={report['mode']} result={'OK' if report['success'] else 'FAILED'}")
        next_state = {"schema_version": 1, "initialized": True, "updated_at": utc_now(), "urls": next_urls}
        if not args.dry_run:
            args.state_file.parent.mkdir(parents=True, exist_ok=True)
            args.state_file.write_text(json.dumps(next_state, indent=2) + "\n", encoding="utf-8")
        result = {
            "generated_at": utc_now(), "mode": args.mode, "dry_run": args.dry_run,
            "host_count": len(reports), "discovered_url_count": sum(item["discovered_url_count"] for item in reports),
            "submitted_url_count": sum(item["submitted_url_count"] for item in reports),
            "success": all_ok, "hosts": reports,
        }
        args.report_file.parent.mkdir(parents=True, exist_ok=True)
        args.report_file.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
        print(f"Total: {result['discovered_url_count']} discovered, {result['submitted_url_count']} submitted.")
        return 0 if all_ok else 1
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
