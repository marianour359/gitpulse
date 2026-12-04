"""Unit tests for gitpulse commit analysis."""

from datetime import datetime, timezone
import unittest

from gitpulse.analyzer import analyze_commits
from gitpulse.git_reader import CommitRecord


def _make_commit(
    commit_hash: str,
    author: str,
    day: int,
    files: tuple[str, ...],
) -> CommitRecord:
    return CommitRecord(
        commit_hash=commit_hash,
        author=author,
        committed_at=datetime(2026, 12, day, 12, 0, tzinfo=timezone.utc),
        subject=f"Commit {commit_hash}",
        files_changed=files,
    )


class AnalyzerTests(unittest.TestCase):
    def test_empty_commits(self) -> None:
        summary = analyze_commits([])
        self.assertEqual(summary.total_commits, 0)
        self.assertEqual(summary.unique_authors, 0)
        self.assertEqual(summary.top_authors, ())
        self.assertEqual(summary.file_churn, ())
        self.assertIsNone(summary.first_commit_date)
        self.assertIsNone(summary.last_commit_date)

    def test_top_authors_and_file_churn(self) -> None:
        commits = [
            _make_commit("1", "Alice", 1, ("app.py", "README.md")),
            _make_commit("2", "Bob", 2, ("app.py", "cli.py")),
            _make_commit("3", "Alice", 4, ("app.py",)),
        ]
        summary = analyze_commits(commits, top_n=2)
        self.assertEqual(summary.total_commits, 3)
        self.assertEqual(summary.unique_authors, 2)
        self.assertEqual(summary.top_authors, (("Alice", 2), ("Bob", 1)))
        self.assertEqual(summary.file_churn[0], ("app.py", 3))
        self.assertEqual(summary.first_commit_date, "2026-12-01")
        self.assertEqual(summary.last_commit_date, "2026-12-04")


if __name__ == "__main__":
    unittest.main()
