import subprocess
import sys
from importlib.metadata import version

import pytest

from git_time_machine import main


def test_help_without_arguments(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["git-time-machine"])
    main()
    output = capsys.readouterr().out
    assert all(name in output for name in ("log", "show", "diff"))


def test_version(monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", ["git-time-machine", "--version"])
    with pytest.raises(SystemExit) as result:
        main()
    assert result.value.code == 0
    assert capsys.readouterr().out.strip() == (
        f"git-time-machine {version('git-time-machine')}"
    )


def test_sample_history(sample_repo):
    for revision, expected in [("HEAD", "second"), ("HEAD^", "first")]:
        content = subprocess.check_output(
            ["git", "show", f"{revision}:notes.txt"], cwd=sample_repo, text=True
        )
        assert content.strip() == expected
