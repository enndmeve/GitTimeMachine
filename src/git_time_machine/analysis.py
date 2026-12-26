"""Summaries of a filtered, immutable selection of commits."""

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date

from .changes import Comparison
from .git_reader import Commit, Repository


@dataclass
class Day:
    count: int = 0
    added: int = 0
    removed: int = 0


@dataclass
class Activity:
    project: str
    filters: str
    commits: tuple[Commit, ...]
    daily: dict[date, Day] = field(default_factory=lambda: defaultdict(Day))
    authors: Counter = field(default_factory=Counter)
    files: Counter = field(default_factory=Counter)


def analyze(repo: Repository, commits, filters="", cancelled=lambda: False):
    data = Activity(repo.root.name, filters, tuple(commits))
    for commit in data.commits:
        if cancelled():
            return None
        parent = commit.parents[0] if commit.parents else None
        changes = Comparison(repo, parent, commit.oid).files()
        data.authors[commit.author] += 1
        data.files.update(sorted({change.path for change in changes}))
        day = data.daily[commit.when.date()]
        day.count += 1
        day.added += sum(change.added or 0 for change in changes)
        day.removed += sum(change.removed or 0 for change in changes)
    return data
