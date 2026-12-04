"""Analyze commit history and compute contributor and file-churn metrics."""

from collections import Counter
from dataclasses import dataclass

from gitpulse.git_reader import CommitRecord


@dataclass(frozen=True)
class AuditSummary:
    """Aggregated metrics for a Git repository's commit history."""

    total_commits: int
    unique_authors: int
    top_authors: tuple[tuple[str, int], ...]
    file_churn: tuple[tuple[str, int], ...]
    first_commit_date: str | None
    last_commit_date: str | None

    def to_dict(self) -> dict[str, object]:
        """Convert the summary into a JSON-serializable dictionary."""
        return {
            "total_commits": self.total_commits,
            "unique_authors": self.unique_authors,
            "top_authors": [
                {"author": name, "commits": count} for name, count in self.top_authors
            ],
            "file_churn": [
                {"file": path, "touches": count} for path, count in self.file_churn
            ],
            "first_commit_date": self.first_commit_date,
            "last_commit_date": self.last_commit_date,
        }


def analyze_commits(
    commits: list[CommitRecord],
    top_n: int = 5,
) -> AuditSummary:
    """Compute commit counts, top authors, and most-changed files."""
    if top_n <= 0:
        raise ValueError("top_n must be a positive integer.")

    if not commits:
        return AuditSummary(
            total_commits=0,
            unique_authors=0,
            top_authors=(),
            file_churn=(),
            first_commit_date=None,
            last_commit_date=None,
        )

    author_counts: Counter[str] = Counter()
    file_counts: Counter[str] = Counter()
    dates = [c.committed_at.date().isoformat() for c in commits]

    for record in commits:
        author_counts[record.author] += 1
        for file_path in record.files_changed:
            file_counts[file_path] += 1

    sorted_authors = tuple(
        sorted(author_counts.items(), key=lambda item: (-item[1], item[0]))[:top_n]
    )
    sorted_files = tuple(
        sorted(file_counts.items(), key=lambda item: (-item[1], item[0]))[:top_n]
    )

    return AuditSummary(
        total_commits=len(commits),
        unique_authors=len(author_counts),
        top_authors=sorted_authors,
        file_churn=sorted_files,
        first_commit_date=min(dates),
        last_commit_date=max(dates),
    )