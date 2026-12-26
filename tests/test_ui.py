import os
import subprocess

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from git_time_machine.ui import QApplication, Window
from git_time_machine.views import render_code


@pytest.fixture
def window():
    app = QApplication.instance() or QApplication([])
    view = Window()
    view.show()
    yield view
    view.close()
    view.pool.waitForDone()
    view.stats_pool.waitForDone()
    app.processEvents()


def settle(view):
    # Opening a repository chains history, file list, and preview requests.
    for _ in range(5):
        assert view.pool.waitForDone(10000)
        QApplication.processEvents()


def test_compare(window, sample_repo):
    window.open_repo(sample_repo)
    settle(window)
    assert window.history.count() == 2
    assert "+second" in window.viewer.toPlainText()
    window.source.click()
    settle(window)
    assert "second" in window.viewer.toPlainText()
    assert "first" not in window.viewer.toPlainText()
    window.patch.click()
    window.history.setCurrentRow(1)
    window.pin.click()
    window.history.setCurrentRow(0)
    settle(window)
    assert window.comparison.start == window.commits[1].oid
    assert "-first" in window.viewer.toPlainText()
    window.swap.click()
    settle(window)
    assert "+first" in window.viewer.toPlainText()
    window.exit_compare.click()
    settle(window)
    assert window.base is None
    assert window.comparison.start is None


def test_filter_and_reload(window, sample_repo):
    window.open_repo(sample_repo / "missing")
    window.open_repo(sample_repo)
    settle(window)
    window.author.setText("TEST")
    window.search.setText("fir")
    window.filter_history()
    settle(window)
    assert window.history.count() == 1
    window.search.setText("no match")
    window.filter_history()
    assert not window.tree.topLevelItemCount()
    assert "无匹配" in window.viewer.toPlainText()
    window.since.setText("2026-13-20")
    window.filter_history()
    assert "日期" in window.viewer.toPlainText()
    window.open_repo(sample_repo / "missing")
    settle(window)
    assert window.repo is None
    assert "目录" in window.viewer.toPlainText()


def test_code_markup():
    html = render_code("@@ -4 +8 @@\n-old\n+<b>new</b>", True)
    assert "&lt;b&gt;" in html
    assert " 4 " in html and " 8 " in html


def test_file_tree_and_deleted_content(window, sample_repo):
    folder = sample_repo / "assets" / "资料"
    folder.mkdir(parents=True)
    (folder / "a.bin").write_bytes(b"\x00binary")
    (folder / "b.txt").write_text("text")
    (sample_repo / "notes.txt").unlink()
    subprocess.run(["git", "add", "."], cwd=sample_repo, check=True)
    subprocess.run(
        ["git", "commit", "-m", "replace notes"], cwd=sample_repo, check=True
    )
    window.open_repo(sample_repo)
    settle(window)
    nested = window.tree.topLevelItem(0).child(0)
    assert nested.text(0) == "资料" and nested.childCount() == 2
    assert "二进制" in window.viewer.toPlainText()
    window.tree.setCurrentItem(window.tree.topLevelItem(1))
    window.source.click()
    settle(window)
    assert "删除前" in window.path.text()
    assert "second" in window.viewer.toPlainText()


def test_preview_limit():
    exact = "row\n" * 5000
    assert "仅预览" not in render_code(exact, False)
    page = render_code(exact + "hidden", False)
    assert "仅预览" in page and "hidden" not in page
    assert render_code("one\n", False).count("<tr ") == 1


def test_picker_refresh_and_comparison(window, sample_repo, monkeypatch):
    from git_time_machine.ui import QFileDialog

    monkeypatch.setattr(
        QFileDialog, "getExistingDirectory", lambda *args: str(sample_repo)
    )
    window.choose()
    settle(window)
    window.pin.click()
    settle(window)
    assert "终点" in window.viewer.toPlainText()
    window.toggle_filters(True)
    window.since.setText("2026-01-02")
    window.until.setText("2026-01-01")
    window.filter_history()
    assert "开始日期" in window.viewer.toPlainText()
    window.toggle_filters(False)
    window.refresh.click()
    settle(window)
    assert window.base is None and window.history.count() == 2
    assert window.tree.topLevelItemCount() == 1


def test_export_errors(window, tmp_path, monkeypatch):
    from git_time_machine.analysis import Activity
    from git_time_machine.statistics_ui import QFileDialog, StatisticsDialog

    dialog = StatisticsDialog(window, "main")
    dialog.receive(0, None, "读取失败")
    assert not dialog.export.isEnabled()
    dialog.receive(0, Activity("demo", "main", ()), None)
    original = tmp_path / "existing.txt"
    original.write_text("keep")
    choices = iter(["", str(original), str(tmp_path / "missing" / "report.html")])
    monkeypatch.setattr(
        QFileDialog, "getSaveFileName", lambda *args: (next(choices), "")
    )
    previous = dialog.message.text()
    dialog.save()
    assert dialog.message.text() == previous
    dialog.save()
    assert "扩展名" in dialog.message.text() and original.read_text() == "keep"
    dialog.save()
    assert "导出失败" in dialog.message.text()
    dialog.close()


def test_filtered_export(window, sample_repo, monkeypatch):
    from git_time_machine.statistics_ui import QFileDialog, StatisticsDialog

    window.open_repo(sample_repo)
    settle(window)
    window.search.setText("second")
    window.stats.click()
    assert window.stats_pool.waitForDone(10000)
    QApplication.processEvents()
    dialog = window.findChild(StatisticsDialog)
    assert dialog.chart.renderer().isValid()
    assert len(dialog.data.commits) == 1
    path = sample_repo.parent / "统计.html"
    monkeypatch.setattr(QFileDialog, "getSaveFileName", lambda *args: (str(path), ""))
    dialog.export.click()
    html = path.read_text(encoding="utf-8")
    assert "标题 second" in html
    assert window.commits[0].oid[:12] in html and window.commits[1].oid[:12] not in html
    dialog.close()
    window.search.setText("no matches")
    window.filter_history()
    assert not window.stats.isEnabled()
