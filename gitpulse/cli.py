"""Command-line interface for auditing Git repositories with gitpulse."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from gitpulse import __version__
from gitpulse.analyzer import AuditSummary, analyze_commits
from gitpulse.git_reader import GitAuditError, read_commits


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gitpulse",
        description="Audit a Git repository's commit activity, top authors, and file churn.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=Path("."),
        help="Path to the target Git repository (default: current directory).",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=5,
        help="Number of top authors and most-changed files to show (default: 5).",
    )
    parser.add_argument(
        "--max-commits",
        type=int,
        default=None,
        help="Maximum number of recent commits to inspect.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output the audit report as JSON.",
    )
    return parser


def _format_text_report(repo_path: Path, summary: AuditSummary) -> str:
    lines = [
        f"Repository: {repo_path.resolve()}",
        f"Total commits: {summary.total_commits}",
        f"Unique authors: {summary.unique_authors}",
    ]
    if summary.first_commit_date and summary.last_commit_date:
        lines.append(
            f"Date range: {summary.first_commit_date} -> {summary.last_commit_date}"
        )

    lines.append("")
    lines.append("Top Authors:")
    if summary.top_authors:
        for author, count in summary.top_authors:
            lines.append(f"  - {author}: {count}")
    else:
        lines.append("  (none)")

    lines.append("")
    lines.append("Most Changed Files:")
    if summary.file_churn:
        for path, touches in summary.file_churn:
            lines.append(f"  - {path}: {touches}")
    else:
        lines.append("  (none)")

    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    try:
        commits = read_commits(args.repo, max_commits=args.max_commits)
        summary = analyze_commits(commits, top_n=args.top)
    except (GitAuditError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        payload = {
            "repository": str(args.repo.resolve()),
            **summary.to_dict(),
        }
        print(json.dumps(payload, indent=2))
    else:
        print(_format_text_report(args.repo, summary))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())