import subprocess
from dataclasses import replace
from datetime import timedelta
from xml.etree import ElementTree

from git_time_machine.analysis import Day, analyze
from git_time_machine.charts import dashboard
from git_time_machine.git_reader import Repository
from git_time_machine.report import report_html


def test_totals_and_escaping(sample_repo):
    repo = Repository(sample_repo)
    commits = repo.history()
    commits[0] = replace(
        commits[0], title="<script>alert(1)</script>", author="Alice & Bob"
    )
    data = analyze(repo, commits, "标题 <test>")
    assert data.daily[commits[0].when.date()] == Day(2, 2, 1)
    assert data.authors == {"Alice & Bob": 1, "Test Author": 1}
    assert data.files == {"notes.txt": 2}
    ElementTree.fromstring(dashboard(data))
    page = report_html(data)
    assert "&lt;script&gt;" in page and "<script>" not in page
    assert "Alice &amp; Bob" in page and "&lt;test&gt;" in page
    assert str(sample_repo) not in page and "dev@example.org" not in page
    assert analyze(repo, commits, cancelled=lambda: True) is None


def test_rename_binary_and_empty(sample_repo):
    repo = Repository(sample_repo)
    (sample_repo / "notes.txt").rename(sample_repo / "新 文件.txt")
    (sample_repo / "data.bin").write_bytes(b"abc\x00")
    subprocess.run(["git", "add", "."], cwd=sample_repo, check=True)
    subprocess.run(
        ["git", "commit", "--no-gpg-sign", "-m", "rename"], cwd=sample_repo, check=True
    )
    data = analyze(repo, repo.history(keyword="rename"))
    assert data.files == {"新 文件.txt": 1, "data.bin": 1}
    assert list(data.daily.values()) == [Day(1, 0, 0)]
    assert "没有提交" in dashboard(analyze(repo, []))


def test_sparse_history_across_years(sample_repo):
    repo = Repository(sample_repo)
    latest, first = repo.history()
    earlier = latest.when - timedelta(days=400)
    data = analyze(repo, [latest, replace(first, when=earlier)])
    svg = dashboard(data)
    ElementTree.fromstring(svg)
    assert "每 15 天汇总" in svg
    assert f"{earlier.date()}  —  {latest.when.date()}" in svg
    assert data.daily[earlier.date()] == Day(1, 1, 0)
    assert len(data.daily) == 2
