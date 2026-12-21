#!/usr/bin/env python3
"""Authenticate to the ORKG production API and verify the current user.

The access token is kept in memory only. Credentials and tokens are never printed,
written to disk, or included in workflow outputs.
"""
from __future__ import annotations

import json
import os
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

TOKEN_URL = "https://accounts.orkg.org/realms/orkg/protocol/openid-connect/token"
API_BASE_URL = "https://orkg.org"


def required_secret(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ValueError(f"Required GitHub Actions secret is missing: {name}")
    return value


def get_access_token(username: str, password: str) -> str:
    payload = urlencode(
        {
            "grant_type": "password",
            "username": username,
            "password": password,
            "client_id": "orkg-client",
        }
    ).encode("utf-8")
    request = Request(
        TOKEN_URL,
        data=payload,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=30) as response:
            token_response = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise RuntimeError(
            f"ORKG identity provider rejected the authentication request (HTTP {error.code}). "
            "Check the ORKG email/password and whether password-grant authentication is enabled."
        ) from None
    except (URLError, TimeoutError, OSError):
        raise RuntimeError("Could not reach the ORKG identity provider.") from None
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RuntimeError("ORKG identity provider returned an invalid token response.") from None

    token = token_response.get("access_token")
    if not isinstance(token, str) or not token:
        raise RuntimeError("ORKG identity provider did not return an access token.")
    return token


def verify_current_user(access_token: str) -> None:
    request = Request(
        f"{API_BASE_URL}/api/user",
        headers={
            "Accept": "application/json",
            "Authorization": f"Bearer {access_token}",
        },
        method="GET",
    )
    try:
        with urlopen(request, timeout=30) as response:
            user = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise RuntimeError(
            f"ORKG issued a token, but the production API rejected it (HTTP {error.code})."
        ) from None
    except (URLError, TimeoutError, OSError):
        raise RuntimeError("Could not reach the ORKG production API.") from None
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise RuntimeError("ORKG production API returned an invalid user response.") from None

    if not isinstance(user, dict) or not user.get("id"):
        raise RuntimeError("ORKG API response did not contain a valid authenticated user.")


def main() -> int:
    try:
        username = required_secret("ORKG_EMAIL")
        password = required_secret("ORKG_PASSWORD")
        access_token = get_access_token(username, password)
        verify_current_user(access_token)
    except ValueError as error:
        print(str(error), file=sys.stderr)
        return 2
    except RuntimeError as error:
        print(f"ORKG authentication check failed: {error}", file=sys.stderr)
        return 1

    print("ORKG authentication check: AUTHENTICATED")
    print("Production API identity verified. No data was created or modified.")
    print("Access token discarded after the check; no credentials or tokens were logged.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
# 2026-12-21: regression check for raw GitHub Actions secret interpolation; keep credential handling unchanged.
