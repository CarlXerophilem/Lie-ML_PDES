"""Check the public replay commands from outside the checkout."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

DELIVERY = Path(__file__).resolve().parents[1]
RUNNER = DELIVERY / "reproduce.py"


class ReplayCommands(unittest.TestCase):
    def test_smoke_from_another_directory(self):
        with tempfile.TemporaryDirectory() as work:
            subprocess.run(
                [sys.executable, RUNNER, "smoke", "--output-dir", "fresh results"],
                cwd=work,
                check=True,
                stdout=subprocess.PIPE,
            )
            out = Path(work) / "fresh results"
            run = json.loads((out / "smoke-run.json").read_text(encoding="utf-8"))
            self.assertEqual(run["files"], ["E1.json"])
            result = json.loads((out / "E1.json").read_text(encoding="utf-8"))
            self.assertEqual(result["discovery"]["basis_dimension"], 4)
            self.assertEqual(result["summary"]["verified_quotients"], 1)

    def test_reject_unsafe_replays(self):
        commands = [
            (["-O", RUNNER], "assertions"),
            ([RUNNER, "--output-dir", DELIVERY / "logs"], "preserve published files"),
        ]
        for args, expected in commands:
            with self.subTest(args=args):
                result = subprocess.run([sys.executable, *args], capture_output=True, text=True)
                self.assertEqual(result.returncode, 2)
                self.assertIn(expected, result.stderr)


if __name__ == "__main__":
    unittest.main()
