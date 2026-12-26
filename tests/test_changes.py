import subprocess
import sys

import pytest

from git_time_machine import main
from git_time_machine.changes import Change, Comparison
from git_time_machine.git_reader import GitError, Repository


def git(path, *args):
    return subprocess.check_output(["git", *args], cwd=path)


def commit(path):
    git(path, "add", "-A")
    git(path, "commit", "--no-gpg-sign", "-m", "update")


def test_root_and_dirty_tree(sample_repo):
    repo = Repository(sample_repo)
    root = Comparison.single(repo, "HEAD^")
    assert root.files() == [Change("A", "notes.txt", None, 1, 0)]
    assert "+first" in root.patch()
    file = sample_repo / "notes.txt"
    file.write_text("staged")
    git(sample_repo, "add", ".")
    file.write_text("local")
    before = git(sample_repo, "rev-parse", "HEAD", ":notes.txt")
    diff = Comparison.between(repo, "HEAD^", "HEAD")
    assert diff.files() == [Change("M", "notes.txt", None, 1, 1)]
    assert "-first" in diff.patch() and "+second" in diff.patch()
    assert file.read_text() == "local"
    assert git(sample_repo, "rev-parse", "HEAD", ":notes.txt") == before
    assert not Comparison.between(repo, "HEAD", "HEAD").files()
    with pytest.raises(GitError):
        Comparison.single(repo, "--help")


def test_rename_binary_delete(sample_repo):
    name = "笔记 [1].txt"
    (sample_repo / "notes.txt").rename(sample_repo / name)
    (sample_repo / "a.bin").write_bytes(b"\0data")
    commit(sample_repo)
    repo = Repository(sample_repo)
    diff = Comparison.single(repo, "HEAD")
    binary, rename = sorted(diff.files(), key=lambda c: c.status)
    assert binary == Change("A", "a.bin", None, None, None)
    assert rename == Change("R", name, "notes.txt", 0, 0)
    assert "rename from" in diff.patch(rename)
    assert "a.bin" not in diff.patch(rename)
    assert diff.content(rename).strip() == b"second"
    (sample_repo / name).unlink()
    commit(sample_repo)
    deletion = Comparison.single(repo, "HEAD")
    (removed,) = deletion.files()
    assert removed.status == "D"
    assert deletion.content(removed).strip() == b"second"
    assert Comparison.between(repo, "HEAD", "HEAD^").files()[0].status == "A"


def test_merge(sample_repo, monkeypatch, capsys):
    git(sample_repo, "switch", "-c", "feature")
    (sample_repo / "extra").write_text("new")
    commit(sample_repo)
    git(sample_repo, "switch", "main")
    git(sample_repo, "merge", "--no-gpg-sign", "--no-ff", "-m", "merge", "feature")
    repo = Repository(sample_repo)
    diff = Comparison.single(repo, "HEAD")
    assert diff.first_parent and diff.start == repo.resolve("HEAD^1")
    assert diff.files() == [Change("A", "extra", None, 1, 0)]
    monkeypatch.setattr(
        sys, "argv", ["git-time-machine", "-C", str(sample_repo), "show"]
    )
    main()
    assert "第一父提交" in capsys.readouterr().out


@pytest.mark.parametrize(
    "args,expected",
    [
        (["log", "--keyword", "sec"], "1 条提交"),
        (["log", "--author", "no-such-user"], "无匹配提交"),
        (["show", "--file", "notes.txt", "--patch"], "-first"),
        (["show", "--file", "notes.txt"], "second"),
        (["diff", "HEAD", "HEAD^", "--patch"], "+first"),
        (["diff", "HEAD", "HEAD"], "无差异"),
    ],
)
def test_commands(sample_repo, monkeypatch, capsys, args, expected):
    monkeypatch.setattr(
        sys, "argv", ["git-time-machine", "-C", str(sample_repo), *args]
    )
    main()
    assert expected in capsys.readouterr().out


@pytest.mark.parametrize(
    "args,message",
    [
        (["show", "--file", "missing.txt"], "变更列表"),
        (["diff", "HEAD", "invalid-ref"], "无法读取"),
        (["log", "--since", "2026-02-01", "--until", "2026-01-01"], "开始日期"),
    ],
)
def test_command_errors(sample_repo, monkeypatch, capsys, args, message):
    monkeypatch.setattr(
        sys, "argv", ["git-time-machine", "-C", str(sample_repo), *args]
    )
    with pytest.raises(SystemExit) as result:
        main()
    assert result.value.code == 2
    assert message in capsys.readouterr().err


def test_binary_cli(sample_repo, monkeypatch, capsys):
    (sample_repo / "image.bin").write_bytes(b"abc\x00def")
    commit(sample_repo)
    monkeypatch.setattr(
        sys,
        "argv",
        ["git-time-machine", "-C", str(sample_repo), "show", "--file", "image.bin"],
    )
    main()
    output = capsys.readouterr().out
    assert "二进制文件" in output and "abc" not in output.splitlines()[-1]
