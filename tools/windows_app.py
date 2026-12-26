"""Windows GUI launcher with an offline smoke test for the packaged app."""

import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from git_time_machine.statistics_ui import StatisticsDialog
from git_time_machine.ui import QApplication, Window, main


def verify(repository: str) -> int:
    """Check a non-empty local repository using the packaged Qt plugins."""
    from git_time_machine.report import report_html

    app = QApplication(["GitTimeMachine", "-platform", "offscreen"])
    window = Window()
    window.show()
    try:
        window.open_repo(repository)
        for _ in range(5):
            if not window.pool.waitForDone(30000):
                return 2
            app.processEvents()
        if not window.history.count() or window.comparison is None:
            return 3
        window.stats.click()
        if not window.stats_pool.waitForDone(60000):
            return 4
        app.processEvents()
        dialog = window.findChild(StatisticsDialog)
        if not dialog or not dialog.data or not dialog.chart.renderer().isValid():
            return 5
        with TemporaryDirectory() as temp:
            page = Path(temp) / "report.html"
            page.write_text(report_html(dialog.data), encoding="utf-8")
            html = page.read_text(encoding="utf-8")
            if "<svg" not in html or window.commits[0].oid[:12] not in html:
                return 6
        dialog.close()
        return 0
    finally:
        window.close()
        app.processEvents()


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--verify":
        sys.exit(verify(sys.argv[2]))
    sys.exit(main())
