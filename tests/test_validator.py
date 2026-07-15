import json
import subprocess
import sys
import unittest
from pathlib import Path

from validator import validator as validator_module


class ValidatorTests(unittest.TestCase):
    def test_format_diagnostic_message_mentions_problem_panel_when_location_is_missing(
        self,
    ) -> None:
        message = validator_module.format_diagnostic_message("boom", "boom")
        self.assertIn("Problems", message)
        self.assertIn("boom", message)

    def test_append_import_troubleshooting_includes_path_hint(self) -> None:
        message = validator_module.append_import_troubleshooting(
            "Could not resolve import", "/tmp/ymmsl"
        )
        self.assertIn("Troubleshooting:", message)
        self.assertIn("/tmp/ymmsl", message)

    def test_validator_emits_json_when_dependency_is_missing(self) -> None:
        repo_root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [
                sys.executable,
                str(repo_root / "validator" / "validator.py"),
                str(repo_root / "README.md"),
            ],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0, msg=result.stderr)
        payload = json.loads(result.stdout)
        self.assertIsInstance(payload, list)
        self.assertTrue(payload, "validator should return at least one diagnostic")
        self.assertIn("message", payload[0])


if __name__ == "__main__":
    unittest.main()
