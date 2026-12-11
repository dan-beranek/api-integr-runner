"""Tests for the central provider secret-presence preflight."""
from __future__ import annotations

import importlib.util
import io
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "runner_preflight",
    ROOT / "scripts/preflight.py",
)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


class ProviderPreflightTests(unittest.TestCase):
    def test_ecosystems_science_provider_maps_to_expected_secret_name(self):
        provider = MODULE.PROVIDERS["ecosystems_science"]
        self.assertEqual(provider.secret_name, "ECOSYSTEMS_API_KEY")

    def test_ecosystems_science_secret_is_reported_configured_without_printing_value(self):
        output = io.StringIO()
        with patch.object(sys, "argv", ["preflight.py", "--provider", "ecosystems_science"]):
            with patch.dict(MODULE.os.environ, {"ECOSYSTEMS_API_KEY": "do-not-print-me"}):
                with redirect_stdout(output):
                    result = MODULE.main()
        self.assertEqual(result, 0)
        self.assertIn("ecosyste.ms Science API: CONFIGURED", output.getvalue())
        self.assertNotIn("do-not-print-me", output.getvalue())

    def test_google_kg_provider_maps_to_expected_secret_name(self):
        provider = MODULE.PROVIDERS["google_kg"]
        self.assertEqual(provider.secret_name, "GOOGLE_KG_API_KEY")

    def test_google_kg_secret_is_reported_configured_without_printing_value(self):
        output = io.StringIO()
        with patch.object(sys, "argv", ["preflight.py", "--provider", "google_kg"]):
            with patch.dict(MODULE.os.environ, {"GOOGLE_KG_API_KEY": "do-not-print-me"}):
                with redirect_stdout(output):
                    result = MODULE.main()
        self.assertEqual(result, 0)
        self.assertIn("Google Knowledge Graph Search API: CONFIGURED", output.getvalue())
        self.assertNotIn("do-not-print-me", output.getvalue())

    def test_google_kg_missing_secret_is_reported_absent(self):
        output = io.StringIO()
        with patch.object(sys, "argv", ["preflight.py", "--provider", "google_kg"]):
            with patch.dict(MODULE.os.environ, {}, clear=True):
                with redirect_stdout(output):
                    result = MODULE.main()
        self.assertEqual(result, 1)
        self.assertIn("Google Knowledge Graph Search API: ABSENT", output.getvalue())


if __name__ == "__main__":
    unittest.main()
