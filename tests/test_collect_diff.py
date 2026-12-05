import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


SCRIPT = (
    Path(__file__).resolve().parents[1] / "skills/m-commit-message/scripts/collect_diff.py"
)


class CollectDiffTest(unittest.TestCase):
    def test_reads_staged_changes_without_unstaged_edits(self):
        with TemporaryDirectory() as directory:
            repo = Path(directory)
            git = ["git", "-C", directory]
            subprocess.run([*git, "init", "--quiet"], check=True)
            tracked = repo / "notes.txt"
            tracked.write_text("original line\n", encoding="utf-8")
            subprocess.run([*git, "add", tracked.name], check=True)
            subprocess.run(
                [
                    *git,
                    "-c", "user.name=CI",
                    "-c", "user.email=ci@example.invalid",
                    "-c", "commit.gpgSign=false",
                    "-c", "core.hooksPath=/dev/null",
                    "commit", "--quiet", "-m", "Create fixture",
                ],
                check=True,
            )
            tracked.write_text("staged line\n", encoding="utf-8")
            subprocess.run([*git, "add", tracked.name], check=True)
            tracked.write_text("unstaged line\n", encoding="utf-8")

            output = subprocess.check_output(
                [sys.executable, str(SCRIPT), "--repo", directory, "--staged"],
                encoding="utf-8",
            )

        result = json.loads(output)
        self.assertEqual(result["scope"], "staged")
        self.assertEqual(result["candidateCount"], 1)
        (diff,) = result["diffs"]
        self.assertIn("-original line\n+staged line", diff)
        self.assertNotIn("unstaged line", diff)
