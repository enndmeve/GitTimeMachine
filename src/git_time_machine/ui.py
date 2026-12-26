"""Desktop browser. Each selection invalidates older outstanding reads."""

import sys
from datetime import date
from html import escape

from PySide6.QtCore import QObject, QRunnable, Qt, QThreadPool, QTimer, Signal, Slot
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QSplitter,
    QTextEdit,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from .analysis import analyze
from .changes import Comparison
from .git_reader import Repository
from .statistics_ui import StatisticsDialog
from .views import STYLE, Timeline, logo, render_code


class Events(QObject):
    finished = Signal(int, object, object)


class Read(QRunnable):
    def __init__(self, events, generation, work):
        super().__init__()
        self.events, self.generation, self.work = events, generation, work

    def run(self):
        try:
            result = self.work()
        except Exception as exc:
            self.events.finished.emit(self.generation, None, str(exc))
        else:
            self.events.finished.emit(self.generation, result, None)


def label(text, style="heading"):
    widget = QLabel(text)
    widget.setTextFormat(Qt.PlainText)
    widget.setObjectName(style)
    return widget


def button(text, action):
    widget = QPushButton(text)
    widget.clicked.connect(action)
    widget.setCursor(Qt.PointingHandCursor)
    return widget


def row(*items):
    layout = QHBoxLayout()
    for item in items:
        if item is None:
            layout.addStretch()
        else:
            layout.addWidget(item)
    return layout


def pane(splitter):
    panel = QWidget()
    layout = QVBoxLayout(panel)
    layout.setContentsMargins(12, 12, 12, 10)
    layout.setSpacing(10)
    splitter.addWidget(panel)
    return layout


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("GitTimeMachine  ·  代码时光机")
        self.resize(1320, 810)
        self.setMinimumSize(980, 590)
        self.setStyleSheet(STYLE)
        icon = logo()
        self.setWindowIcon(icon)
        self.pool = QThreadPool(self)
        self.pool.setMaxThreadCount(3)
        self.stats_pool = QThreadPool(self)
        self.stats_pool.setMaxThreadCount(1)
        self.events = Events()
        self.events.finished.connect(self.complete)
        self.generation = 0
        self.repo = self.base = self.comparison = None
        self.commits = []
        body = QWidget()
        self.setCentralWidget(body)
        layout = QVBoxLayout(body)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        bar = QWidget()
        bar.setObjectName("bar")
        mark = label("")
        mark.setPixmap(icon.pixmap(34, 34))
        self.project = label("选择本地 Git 仓库")
        self.branch = label("", "accent")
        self.refresh = button("刷新", self.reload)
        self.stats = button("开发统计", self.open_stats)
        self.stats.setEnabled(False)
        self.refresh.setEnabled(False)
        choose = button("打开仓库", self.choose)
        choose.setObjectName("open")
        top = row(
            mark,
            label("GitTimeMachine", "brand"),
            label("   /   ", "muted"),
            self.project,
            self.branch,
            None,
            self.stats,
            self.refresh,
            choose,
        )
        top.setContentsMargins(18, 12, 18, 12)
        bar.setLayout(top)
        layout.addWidget(bar)

        split = QSplitter()
        split.setChildrenCollapsible(False)
        split.setHandleWidth(1)
        layout.addWidget(split, 1)
        left = pane(split)
        self.count = label("", "accent")
        toggle = button("筛选", self.toggle_filters)
        toggle.setCheckable(True)
        left.addLayout(row(label("提交时间轴"), self.count, None, toggle))
        self.search = QLineEdit()
        self.search.setPlaceholderText("搜索提交标题")
        self.search.setClearButtonEnabled(True)
        left.addWidget(self.search)
        self.filters = QWidget()
        filters = QVBoxLayout(self.filters)
        filters.setContentsMargins(0, 0, 0, 0)
        self.author, self.since, self.until = QLineEdit(), QLineEdit(), QLineEdit()
        self.inputs = (self.search, self.author, self.since, self.until)
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.filter_history)
        self.author.setPlaceholderText("作者")
        self.since.setPlaceholderText("起始 YYYY-MM-DD")
        self.until.setPlaceholderText("结束 YYYY-MM-DD")
        for field in self.inputs:
            field.textChanged.connect(lambda: self.timer.start(200))
        filters.addLayout(row(self.author, button("清空", self.reset)))
        filters.addLayout(row(self.since, self.until))
        self.filters.hide()
        left.addWidget(self.filters)
        self.history = QListWidget()
        self.history.setItemDelegate(Timeline(self.history))
        self.history.setUniformItemSizes(True)
        self.history.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.history.currentItemChanged.connect(self.select_commit)
        left.addWidget(self.history)
        self.pin = button("将选中提交设为比较起点", self.pin_commit)
        left.addWidget(self.pin)

        middle = pane(split)
        self.summary = label("", "summary")
        middle.addLayout(row(label("变更文件"), None, self.summary))
        self.direction = label("", "accent")
        middle.addWidget(self.direction)
        self.swap = button("交换方向", self.reverse)
        self.exit_compare = button("结束比较", self.unpin)
        middle.addLayout(row(self.swap, self.exit_compare))
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(14)
        self.tree.currentItemChanged.connect(self.select_file)
        middle.addWidget(self.tree)
        self.info = label("", "muted")
        self.info.setWordWrap(True)
        middle.addWidget(self.info)

        right = pane(split)
        self.path = label("文件预览")
        self.path.setWordWrap(True)
        self.patch = button("差异", lambda: self.mode(True))
        self.source = button("原文", lambda: self.mode(False))
        for b in (self.patch, self.source):
            b.setCheckable(True)
        self.patch.setChecked(True)
        header = row(self.path, self.patch, self.source)
        header.setStretch(0, 1)
        right.addLayout(header)
        self.viewer = QTextEdit()
        self.viewer.setReadOnly(True)
        self.viewer.setLineWrapMode(QTextEdit.NoWrap)
        right.addWidget(self.viewer)
        split.setSizes([342, 280, 698])
        self.status = label("", "muted")
        self.status.setContentsMargins(16, 7, 16, 7)
        layout.addWidget(self.status)
        self.clear_details()
        self.viewer.setHtml(
            '<center><br><br><br><br><h2 style="color:#67e1ca">从一次提交开始</h2>'
            "<p>打开本地仓库，选择提交即可查看代码变化。</p></center>"
        )
        self.status.setText("只读浏览    ·    仅显示已提交的内容")
        self.setAcceptDrops(True)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls() and event.mimeData().urls()[0].isLocalFile():
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.open_repo(event.mimeData().urls()[0].toLocalFile())

    def invalidate(self):
        self.status.setText("只读浏览    ·    仅显示已提交的内容")
        self.generation += 1
        self.pool.clear()

    def read(self, work, callback):
        self.invalidate()
        self.callback = callback
        self.status.setText("正在读取 Git 记录…")
        self.pool.start(Read(self.events, self.generation, work))

    @Slot(int, object, object)
    def complete(self, generation, result, error):
        if generation != self.generation:
            return
        if error:
            self.status.setText("读取失败，请查看右侧详情")
            self.viewer.setPlainText(error)
            return
        self.status.setText("只读浏览    ·    仅显示已提交的内容")
        self.callback(result)

    def open_stats(self):
        if self.timer.isActive():
            self.filter_history()
        if not self.history.count():
            return
        repo = self.repo
        commits = tuple(
            self.history.item(i).data(Qt.UserRole) for i in range(self.history.count())
        )
        filters = [self.branch_name]
        for key, field in zip(("标题", "作者", "自", "至"), self.inputs, strict=True):
            if field.text().strip():
                filters.append(f"{key} {field.text().strip()}")
        scope = "  ·  ".join(filters)
        dialog = StatisticsDialog(self, repo.root.name + "  /  " + scope)
        events = Events()
        events.finished.connect(dialog.receive, Qt.QueuedConnection)
        dialog.events = events
        cancel = dialog.cancelled
        dialog.open()
        self.stats_pool.start(
            Read(events, 0, lambda: analyze(repo, commits, scope, cancel.is_set))
        )

    def choose(self):
        path = QFileDialog.getExistingDirectory(self, "选择本地仓库")
        if path:
            self.open_repo(path)

    def reload(self):
        if self.repo:
            self.open_repo(self.repo.root)

    def open_repo(self, path):
        self.repo = self.base = None
        self.commits = []
        self.refresh.setEnabled(False)
        self.reset()
        for field in self.inputs:
            field.setEnabled(False)
        self.project.setText("选择本地 Git 仓库")
        self.project.setToolTip("")
        self.branch.clear()

        def load():
            repo = Repository(path)
            return repo, repo.branch, repo.history()

        self.read(load, self.loaded)

    def loaded(self, result):
        self.repo, branch, self.commits = result
        self.branch_name = branch
        for field in self.inputs:
            field.setEnabled(True)
        self.project.setText(self.repo.root.name[:36])
        self.project.setToolTip(str(self.repo.root))
        self.branch.setText("  /  " + branch[:30])
        self.refresh.setEnabled(True)
        self.filter_history()

    def toggle_filters(self, checked):
        self.filters.setVisible(checked)
        if not checked:
            for field in self.inputs[1:]:
                field.clear()

    def reset(self):
        for field in self.inputs:
            field.clear()
        self.timer.stop()
        self.filter_history()

    def filter_history(self):
        self.timer.stop()
        self.history.clear()
        self.clear_details()
        self.count.setText("0")
        self.stats.setEnabled(False)
        if not self.repo:
            return
        keyword, author, start, end = [f.text().strip().casefold() for f in self.inputs]
        try:
            low = date.fromisoformat(start) if start else date.min
            high = date.fromisoformat(end) if end else date.max
        except ValueError:
            self.viewer.setPlainText("日期格式为 YYYY-MM-DD")
            return
        if low > high:
            self.viewer.setPlainText("开始日期不能晚于结束日期")
            return
        for c in self.commits:
            if (
                keyword in c.title.casefold()
                and author in c.author.casefold()
                and low <= c.when.date() <= high
            ):
                item = QListWidgetItem()
                item.setData(Qt.UserRole, c)
                item.setToolTip(escape(c.title))
                self.history.addItem(item)
        n = self.history.count()
        self.count.setText(str(n))
        if n:
            self.stats.setEnabled(True)
            self.history.setCurrentRow(0)
        else:
            self.viewer.setPlainText(
                "无匹配提交" if self.commits else "空仓库，请先创建首次提交"
            )

    def clear_details(self):
        self.patch.setEnabled(False)
        self.source.setEnabled(False)
        self.invalidate()
        self.comparison = None
        self.tree.clear()
        self.summary.clear()
        self.direction.clear()
        self.info.clear()
        self.path.setText("文件预览")
        self.viewer.clear()
        self.pin.setEnabled(bool(self.history.currentItem()))
        self.swap.setVisible(bool(self.base))
        self.exit_compare.setVisible(bool(self.base))
        self.swap.setEnabled(bool(self.history.currentItem()))
        self.pin.setText(
            f"比较起点   {self.base[:8]}" if self.base else "将选中提交设为比较起点"
        )

    def pin_commit(self):
        self.base = self.history.currentItem().data(Qt.UserRole).oid
        self.select_commit(self.history.currentItem())

    def unpin(self):
        self.base = None
        self.select_commit(self.history.currentItem())

    def reverse(self):
        old = self.base
        self.base = self.history.currentItem().data(Qt.UserRole).oid
        target = next(c for c in self.commits if c.oid == old)
        self.reset()
        self.history.setCurrentRow(self.commits.index(target))

    def select_commit(self, item, previous=None):
        self.clear_details()
        if not item:
            return
        repo, base, end = self.repo, self.base, item.data(Qt.UserRole).oid

        def compare():
            diff = (
                Comparison.between(repo, base, end)
                if base
                else Comparison.single(repo, end)
            )
            return diff, diff.files()

        self.read(compare, self.populate)

    def populate(self, result):
        self.comparison, files = result
        diff = self.comparison
        self.direction.setText(f"{(diff.start or '空树')[:8]}  →  {diff.end[:8]}")
        self.summary.setText(
            f"+{sum(f.added or 0 for f in files)}   −{sum(f.removed or 0 for f in files)}"
        )
        self.info.setText(
            f"{len(files)} 个文件"
            + ("  ·  相对第一父提交" if diff.first_parent else "")
        )
        if not files:
            self.viewer.setPlainText(
                "请选择另一个提交作为终点" if self.base == diff.end else "无差异"
            )
            return
        folders = {"": self.tree.invisibleRootItem()}
        first = None
        for f in files:
            parent = ""
            *dirs, name = f.path.split("/")
            for folder in dirs:
                key = parent + folder + "/"
                if key not in folders:
                    folders[key] = QTreeWidgetItem(folders[parent], [folder])
                parent = key
            leaf = QTreeWidgetItem(folders[parent], [f.status + "   " + name])
            leaf.setData(0, Qt.UserRole, f)
            leaf.setToolTip(0, escape(f.path))
            leaf.setForeground(
                0,
                QColor(
                    {"A": "#79dfb1", "D": "#ff8fa1", "R": "#d4adff"}.get(
                        f.status, "#97c6ff"
                    )
                ),
            )
            if first is None:
                first = leaf
        self.tree.expandAll()
        self.tree.setCurrentItem(first)

    def mode(self, patch):
        self.patch.setChecked(patch)
        self.source.setChecked(not patch)
        self.select_file(self.tree.currentItem())

    def select_file(self, item, previous=None):
        self.invalidate()
        self.viewer.clear()
        self.path.setText("文件预览")
        change = item.data(0, Qt.UserRole) if item else None
        self.patch.setEnabled(change is not None)
        self.source.setEnabled(change is not None)
        if not change:
            return
        diff, patch = self.comparison, self.patch.isChecked()
        name = (
            change.previous_path + " → " if change.previous_path else ""
        ) + change.path
        self.path.setText(
            name + "  · 删除前" if not patch and change.status == "D" else name
        )
        if change.added is None:
            self.viewer.setPlainText("二进制文件，无法预览文本")
            return

        def render():
            text = (
                diff.patch(change)
                if patch
                else diff.content(change).decode(errors="replace")
            )
            return render_code(text, patch) if text else "空文件"

        self.read(render, self.viewer.setHtml)


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    palette = app.palette()
    palette.setColor(QPalette.Base, QColor("#101621"))
    palette.setColor(QPalette.Text, QColor("#e1eaf4"))
    app.setPalette(palette)
    window = Window()
    window.show()
    if len(sys.argv) > 1:
        window.open_repo(sys.argv[1])
    return app.exec()
