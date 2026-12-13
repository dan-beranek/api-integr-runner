#!/usr/bin/env python3
"""Check whether selected provider secrets are present.

This script does not make network requests, validate credentials, or print values.
"""
from __future__ import annotations

import argparse
import os
import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class Provider:
    label: str
    secret_name: str


PROVIDERS: dict[str, Provider] = {
    "openai": Provider("OpenAI API", "OPENAI_API_KEY"),
    "geekflare": Provider("Geekflare API", "GEEKFLARE_API_KEY"),
    "perplexity": Provider("Perplexity API", "PERPLEXITY_API_KEY"),
    "serper": Provider("Serper classic SERP API", "SERPER_API_KEY"),
    "ecosystems_science": Provider("ecosyste.ms Science API", "ECOSYSTEMS_API_KEY"),
    "google_kg": Provider("Google Knowledge Graph Search API", "GOOGLE_KG_API_KEY"),
    "zenodo": Provider("Zenodo Deposit API", "ZENODO_API_TOKEN"),
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--provider",
        choices=("all", *PROVIDERS.keys()),
        default="all",
        help="Provider whose secret presence should be checked.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    selected = PROVIDERS if args.provider == "all" else {args.provider: PROVIDERS[args.provider]}

    print("API Integration Runner — secret presence preflight")
    print("No provider API requests will be made. Secret values are never displayed.")
    print()

    missing: list[str] = []
    for key, provider in selected.items():
        value = os.environ.get(provider.secret_name, "")
        configured = bool(value.strip())
        status = "CONFIGURED" if configured else "ABSENT"
        print(f"{provider.label}: {status}")
        if not configured:
            missing.append(key)

    print()
    if missing:
        print("Preflight result: INCOMPLETE")
        print("Add the missing repository secret(s) in GitHub Settings.")
        return 1

    print("Preflight result: CONFIGURED")
    print("This confirms secret presence only, not credential validity or billing.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        print("Preflight interrupted.", file=sys.stderr)
        raise SystemExit(130)
