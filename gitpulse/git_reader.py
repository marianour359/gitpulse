"""Safe wrapper around git log to read commit history and file churn."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import subprocess


class GitAuditError(RuntimeError):
    """Raised when a Git command fails or the target is not a valid repository."""


@dataclass(frozen=True)
class CommitRecord:
    """Represents a single parsed Git commit."""

    commit_hash: str
    author: str
    committed_at: datetime
    subject: str
    files_changed: tuple[str, ...]


def read_commits(repo_path: Path, max_commits: int | None = None) -> list[CommitRecord]:
    """Read commits and touched file paths from a Git repository."""
    if not repo_path.exists() or not repo_path.is_dir():
        raise GitAuditError(f"Repository path does not exist: {repo_path}")

    record_sep = "\x1e"
    field_sep = "\x1f"
    cmd = [
        "git",
        "-C",
        str(repo_path),
        "log",
        f"--pretty=format:{record_sep}%H{field_sep}%an{field_sep}%aI{field_sep}%s",
        "--name-only",
    ]
    if max_commits is not None:
        if max_commits <= 0:
            raise GitAuditError("max_commits must be a positive integer.")
        cmd.extend(["-n", str(max_commits)])

    try:
        completed = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
    except FileNotFoundError as exc:
        raise GitAuditError("Git is not installed or not available in PATH.") from exc

    if completed.returncode != 0:
        stderr = completed.stderr.strip() or "unknown git error"
        raise GitAuditError(f"Failed to read git log: {stderr}")

    commits: list[CommitRecord] = []
    raw_blocks = completed.stdout.split(record_sep)

    for block in raw_blocks:
        cleaned = block.strip()
        if not cleaned:
            continue

        lines = cleaned.splitlines()
        header_parts = lines[0].split(field_sep)
        if len(header_parts) < 4:
            continue

        commit_hash, author, iso_date, subject = (
            header_parts[0].strip(),
            header_parts[1].strip(),
            header_parts[2].strip(),
            header_parts[3].strip(),
        )
        committed_at = datetime.fromisoformat(iso_date)

        files: list[str] = []
        seen_files: set[str] = set()
        for raw_file in lines[1:]:
            path_str = raw_file.strip()
            if path_str and path_str not in seen_files:
                seen_files.add(path_str)
                files.append(path_str)

        commits.append(
            CommitRecord(
                commit_hash=commit_hash,
                author=author,
                committed_at=committed_at,
                subject=subject,
                files_changed=tuple(files),
            )
        )

    return commits
