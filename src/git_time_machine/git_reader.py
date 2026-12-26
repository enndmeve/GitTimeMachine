"""Read committed history without checking out files."""

import os
import subprocess
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path


class GitError(Exception):
    """A repository or revision could not be read."""


@dataclass(frozen=True)
class Commit:
    oid: str
    parents: tuple[str, ...]
    author: str
    when: datetime
    title: str


class Repository:
    def __init__(self, path: str | Path):
        self.root = Path(path).resolve()
        if not self.root.is_dir():
            raise GitError("请选择存在的目录")
        root = self._git("rev-parse", "--show-toplevel").removesuffix(b"\n")
        self.root = Path(os.fsdecode(root))

    def _git(self, *args: str, allow_missing=False) -> bytes:
        env = os.environ.copy()
        for key in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_COMMON_DIR"):
            env.pop(key, None)
        try:
            result = subprocess.run(
                [
                    "git",
                    "--no-pager",
                    "--no-optional-locks",
                    "--literal-pathspecs",
                    "-c",
                    "log.showSignature=false",
                    *args,
                ],
                cwd=self.root,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                capture_output=True,
                env=env,
            )
        except FileNotFoundError as exc:
            raise GitError("请检查仓库目录和 Git 安装路径") from exc
        if result.returncode == 1 and allow_missing:
            return b""
        if result.returncode:
            detail = result.stderr.decode(errors="replace").strip()
            raise GitError(f"无法读取 Git 仓库或版本，请检查目录和提交号。{detail}")
        return result.stdout

    @property
    def branch(self) -> str:
        name = self._git("symbolic-ref", "-q", "--short", "HEAD", allow_missing=True)
        return name.decode().rstrip("\n") or "HEAD (detached)"

    def resolve(self, revision: str) -> str:
        return (
            self._git(
                "rev-parse", "--verify", "--end-of-options", revision + "^{commit}"
            )
            .decode()
            .strip()
        )

    def history(
        self,
        *,
        author="",
        keyword="",
        since: date | None = None,
        until: date | None = None,
    ) -> list[Commit]:
        """Filter HEAD ancestry by local calendar day, including both endpoints."""
        if since and until and since > until:
            raise GitError("开始日期不能晚于结束日期")
        head = self._git("rev-parse", "--verify", "--quiet", "HEAD", allow_missing=True)
        if not head:
            return []
        data = self._git(
            "log",
            "--topo-order",
            "--encoding=UTF-8",
            "-z",
            "--format=%H%x00%P%x00%an%x00%ct%x00%s",
            head.decode().strip(),
            "--",
        )
        fields = iter(data.removesuffix(b"\0").decode(errors="replace").split("\0"))
        commits = []
        for oid, parents, name, timestamp, title in zip(*[fields] * 5, strict=True):
            when = datetime.fromtimestamp(int(timestamp)).astimezone()
            if since and when.date() < since or until and when.date() > until:
                continue
            if (
                author.casefold() in name.casefold()
                and keyword.casefold() in title.casefold()
            ):
                commits.append(Commit(oid, tuple(parents.split()), name, when, title))
        return commits
