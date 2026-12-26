import subprocess
from pathlib import Path

import pytest


@pytest.fixture
def sample_repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "Test Author")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "dev@example.org")
        monkeypatch.setenv(f"GIT_{role}_DATE", "2026-01-01T12:00:00+00:00")

    def git(*args: str) -> None:
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-b", "main")
    for text in ("first", "second"):
        (tmp_path / "notes.txt").write_text(text + "\n", encoding="utf-8")
        git("add", "notes.txt")
        git("commit", "--no-gpg-sign", "-m", text)
    return tmp_path
