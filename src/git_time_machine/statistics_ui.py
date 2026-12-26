"""Activity dashboard and atomic report export."""

from pathlib import Path
from threading import Event

from PySide6.QtCore import QByteArray, QIODevice, QSaveFile, Qt
from PySide6.QtSvgWidgets import QSvgWidget
from PySide6.QtWidgets import (
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
)

from .charts import dashboard
from .report import NOTE, report_html


class StatisticsDialog(QDialog):
    def __init__(self, parent, filters):
        super().__init__(parent)
        self.setWindowTitle("GitTimeMachine  ·  开发统计")
        self.setAttribute(Qt.WA_DeleteOnClose)
        self.cancelled = Event()
        self.finished.connect(lambda: self.cancelled.set())
        self.data = None
        self.resize(1128, 810)
        self.setMinimumSize(780, 560)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        head = QHBoxLayout()
        title = QLabel("开发统计")
        title.setObjectName("brand")
        head.addWidget(title)
        subtitle = QLabel(filters)
        subtitle.setTextFormat(Qt.PlainText)
        subtitle.setWordWrap(True)
        head.addWidget(subtitle, 1)
        self.export = QPushButton("导出 HTML 报告")
        self.export.setObjectName("open")
        self.export.setEnabled(False)
        self.export.clicked.connect(self.save)
        head.addWidget(self.export)
        layout.addLayout(head)
        self.chart = QSvgWidget()
        layout.addWidget(self.chart, 1)
        self.message = QLabel("正在按提交读取变更…")
        self.message.setTextFormat(Qt.PlainText)
        self.message.setWordWrap(True)
        layout.addWidget(self.message)

    def receive(self, generation, data, error):
        if self.cancelled.is_set():
            return
        if error:
            self.message.setText(error)
            return
        self.data = data
        self.chart.load(QByteArray(dashboard(data).encode("utf-8", errors="replace")))
        self.chart.renderer().setAspectRatioMode(Qt.KeepAspectRatio)
        self.export.setEnabled(True)
        self.message.setText(NOTE)

    def save(self):
        name, _ = QFileDialog.getSaveFileName(
            self,
            "导出离线报告",
            str(Path.home() / f"{self.data.project}-activity.html"),
            "HTML (*.html)",
        )
        if not name:
            return
        if not name.lower().endswith((".html", ".htm")):
            self.message.setText("请使用 .html 文件扩展名")
            return
        output = QSaveFile(name)
        raw = report_html(self.data).encode("utf-8", errors="replace")
        if (
            not output.open(QIODevice.WriteOnly)
            or output.write(raw) != len(raw)
            or not output.commit()
        ):
            self.message.setText("导出失败  " + output.errorString())
            return
        self.message.setText("已导出  " + name)
