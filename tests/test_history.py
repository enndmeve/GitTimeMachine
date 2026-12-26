import subprocess
from datetime import timedelta

import pytest

from git_time_machine.git_reader import GitError, Repository


def test_history(sample_repo):
    folder = sample_repo / "子 目录"
    folder.mkdir()
    repo = Repository(folder)
    assert repo.root == sample_repo.resolve()
    assert repo.branch == "main"
    last, first = repo.history()
    assert last.parents == (first.oid,)
    assert first.parents == ()
    assert first.title == "first"
    assert last.oid == repo.resolve("HEAD")
    day = last.when.date()
    assert repo.history(author="TEST", keyword="SEC", since=day, until=day) == [last]
    assert not repo.history(since=day + timedelta(days=1))
    with pytest.raises(GitError):
        repo.history(since=day, until=day - timedelta(days=1))
    subprocess.run(["git", "switch", "--detach", "HEAD"], cwd=sample_repo, check=True)
    assert "detached" in repo.branch


def test_empty_and_invalid(tmp_path):
    with pytest.raises(GitError):
        Repository(tmp_path / "missing")
    with pytest.raises(GitError):
        Repository(tmp_path)
    subprocess.run(["git", "init", "-b", "main"], cwd=tmp_path, check=True)
    assert Repository(tmp_path).history() == []


def test_missing_git(tmp_path, monkeypatch):
    def missing(*args, **kwargs):
        raise FileNotFoundError("git")

    monkeypatch.setattr(subprocess, "run", missing)
    with pytest.raises(GitError, match="Git 安装路径"):
        Repository(tmp_path)
