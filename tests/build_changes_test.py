#!/usr/bin/env python3
"""Exercise the real packaging helper against deterministic local Git history."""
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build-changes.py"


def git(repo, *args):
    return subprocess.check_output(
        ["git", "-c", "core.hooksPath=/dev/null", "-C", str(repo), *args],
        text=True, stderr=subprocess.DEVNULL,
    ).strip()


class ReleaseChanges(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hemato-changes-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.repo = self.root / "repo"
        self.repo.mkdir()
        git(self.repo, "init", "-b", "main")
        git(self.repo, "config", "user.name", "Build Fixture")
        git(self.repo, "config", "user.email", "fixture@example.invalid")

    def commit(self, message):
        git(self.repo, "commit", "--allow-empty", "-m", message)

    def merge(self, number, name, title, *messages):
        branch = f"feature/{name}"
        git(self.repo, "checkout", "-b", branch)
        for message in messages:
            self.commit(message)
        git(self.repo, "checkout", "main")
        git(self.repo, "merge", "--no-ff", branch, "-m",
            f"Merge pull request #{number} from example/{branch}\n\n{title}")

    def run_helper(self, repo=None, *args, expected_return=0):
        dest = self.root / f"changes-{len(list(self.root.glob('changes-*')))}"
        result = subprocess.run(
            [sys.executable, str(SCRIPT), str(dest), *args],
            cwd=repo or self.repo, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, expected_return, result.stderr)
        return dest.read_bytes() if expected_return == 0 else None

    def test_previous_first_parent_release_excludes_old_and_side_history(self):
        self.commit("Ancient unrelated change")
        git(self.repo, "tag", "-a", "v0.1.0-alpha.7", "-m", "Past release")
        self.merge(11, "older", "Add previous release feature", "Old feature implementation")
        git(self.repo, "tag", "v0.1.0-alpha.8")
        self.merge(12, "images", "Fit decoded images to content", "Internal work A", "Internal work B")
        # A higher alpha tag on a merged side commit cannot define a main release boundary.
        git(self.repo, "tag", "v0.1.0-alpha.99", "HEAD^2")
        self.merge(13, "menu", "Show installed version (About)", "Internal UI work")
        self.commit("Validate local metadata")
        git(self.repo, "tag", "v0.1.0-alpha.9")
        self.assertEqual(
            self.run_helper(None, "--release-tag", "v0.1.0-alpha.9", "--require-complete-history"),
            b"Validate local metadata\nPR #13: Show installed version (About)\nPR #12: Fit decoded images to content\n",
        )

    def test_single_release_delta_not_padded_with_older_commits(self):
        self.commit("Older commit A")
        self.commit("Older commit B")
        git(self.repo, "tag", "v0.1.0-alpha.10")
        self.merge(14, "history", "Show actual shipped PR summary", "Change generator", "Add test")
        git(self.repo, "tag", "v0.1.0-alpha.11")
        self.assertEqual(self.run_helper(), b"PR #14: Show actual shipped PR summary\n")

    def test_shallow_genuine_merge_message_and_release_guard(self):
        self.commit("First release")
        git(self.repo, "tag", "v0.1.0-alpha.1")
        self.merge(15, "native", "Native menu and installed version", "Internal work")
        shallow = self.root / "shallow"
        subprocess.run(["git", "clone", "--depth=1", "--branch", "main",
                        self.repo.as_uri(), str(shallow)], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.assertEqual(git(shallow, "rev-parse", "--is-shallow-repository"), "true")
        self.assertEqual(self.run_helper(shallow), b"PR #15: Native menu and installed version\n")
        self.run_helper(shallow, "--require-complete-history", expected_return=2)

    def test_untagged_and_generic_merge_fallback_bounded_ascii(self):
        self.commit("Initial content")
        git(self.repo, "checkout", "-b", "feature/generic")
        self.commit("First inherited change")
        self.commit("Fix input " + "é" + "x" * 220)
        git(self.repo, "checkout", "main")
        git(self.repo, "merge", "--no-ff", "feature/generic", "-m", "Merge branch 'feature/generic'")
        lines = self.run_helper().splitlines()
        self.assertEqual(len(lines), 3)
        self.assertTrue(lines[0].startswith(b"Fix input ?"))
        self.assertEqual(len(lines[0]), 180)
        self.assertEqual(lines[1:], [b"First inherited change", b"Initial content"])
        self.assertTrue(all(32 <= char <= 126 for line in lines for char in line))

    def test_same_commit_retag_does_not_repeat_previous_release(self):
        self.commit("Already shipped")
        git(self.repo, "tag", "-a", "v0.1.0-alpha.2", "-m", "Earlier tag")
        git(self.repo, "tag", "v0.1.0-alpha.3")
        self.assertEqual(self.run_helper(None, "--release-tag", "v0.1.0-alpha.3"), b"")
        self.commit("Unreleased commit")
        self.run_helper(None, "--release-tag", "v0.1.0-alpha.3", expected_return=2)

    def test_three_newest_entries_and_no_branch_noise(self):
        self.commit("Earlier release")
        git(self.repo, "tag", "v0.1.0-alpha.1")
        for number in range(2, 7):
            self.merge(number, str(number), f"Included change {number}", f"Internal work {number}")
        self.assertEqual(
            self.run_helper(),
            b"PR #6: Included change 6\nPR #5: Included change 5\nPR #4: Included change 4\n",
        )

    def test_shallow_generic_merge_omitted_without_retained_provenance(self):
        self.commit("Parent")
        git(self.repo, "checkout", "-b", "feature/other")
        self.commit("Actual side change")
        git(self.repo, "checkout", "main")
        git(self.repo, "merge", "--no-ff", "feature/other", "-m", "Merge branch 'feature/other'")
        shallow = self.root / "shallow"
        subprocess.run(["git", "clone", "--depth=1", "--branch", "main",
                        self.repo.as_uri(), str(shallow)], check=True,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.assertEqual(self.run_helper(shallow), b"")

    def test_existing_output_is_never_overwritten(self):
        self.commit("Real change")
        dest = self.root / "existing"
        dest.write_bytes(b"existing")
        result = subprocess.run([sys.executable, str(SCRIPT), str(dest)], cwd=self.repo, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(dest.read_bytes(), b"existing")


if __name__ == "__main__":
    unittest.main()
