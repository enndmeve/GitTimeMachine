"""Compare committed snapshots using Git's own rename and line counting rules."""

import os
from dataclasses import dataclass

from .git_reader import GitError, Repository


@dataclass(frozen=True)
class Change:
    status: str
    path: str
    previous_path: str | None
    added: int | None
    removed: int | None


def parse_changes(data: bytes) -> list[Change]:
    """Git emits all raw records first, followed by matching numstat records."""
    if not data:
        return []
    parts = iter(data.removesuffix(b"\0").split(b"\0"))
    files = []
    item = next(parts)
    while item.startswith(b":"):
        status = item.split()[-1].decode()[0]
        old_path = os.fsdecode(next(parts)) if status in "RC" else None
        files.append((status, os.fsdecode(next(parts)), old_path))
        item = next(parts)
    changes = []
    for status, path, old_path in files:
        additions, deletions, name = item.split(b"\t", 2)
        if not name:
            next(parts)  # old name of a rename or copy
            name = next(parts)
        if os.fsdecode(name) != path:
            raise GitError("文件变更与统计记录不匹配")
        changes.append(
            Change(
                status,
                path,
                old_path,
                None if additions == b"-" else int(additions),
                None if deletions == b"-" else int(deletions),
            )
        )
        item = next(parts, b"")
    return changes


@dataclass(frozen=True)
class Comparison:
    repo: Repository
    start: str | None
    end: str
    first_parent: bool = False

    @classmethod
    def between(cls, repo: Repository, start: str, end: str):
        return cls(repo, repo.resolve(start), repo.resolve(end))

    @classmethod
    def single(cls, repo: Repository, revision: str):
        end = repo.resolve(revision)
        parents = (
            repo._git("rev-list", "--parents", "-1", end, "--").decode().split()[1:]
        )
        return cls(repo, parents[0] if parents else None, end, len(parents) > 1)

    def _diff(self, *options: str, paths=()) -> bytes:
        revisions = (self.start, self.end) if self.start else ("--root", self.end)
        return self.repo._git(
            "diff-tree",
            "-r",
            "--no-commit-id",
            "--no-ext-diff",
            "--no-textconv",
            "--no-color",
            "-M",
            *options,
            *revisions,
            "--",
            *paths,
        )

    def files(self) -> list[Change]:
        return parse_changes(self._diff("--raw", "--numstat", "-z"))

    def patch(self, change: Change | None = None) -> str:
        paths = []
        if change:
            if change.previous_path:
                paths.append(change.previous_path)
            paths.append(change.path)
        return self._diff("-p", paths=paths).decode(errors="replace")

    def content(self, change: Change) -> bytes:
        """Deleted files are read from the starting tree."""
        revision = self.start if change.status == "D" else self.end
        return self.repo._git("cat-file", "blob", f"{revision}:{change.path}")
