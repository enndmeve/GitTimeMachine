import os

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
