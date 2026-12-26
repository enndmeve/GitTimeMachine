"""Timeline drawing and read-only source presentation."""

import re
from html import escape

from PySide6.QtCore import QPoint, QSize, Qt
from PySide6.QtGui import QColor, QFont, QFontMetrics, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QStyle, QStyledItemDelegate

STYLE = """
QWidget { background:#111620; color:#dce4f1; font: 10pt "Microsoft YaHei UI"; }
QLabel { background:transparent; }
#bar {background:#191f2c; border-bottom:1px solid #30394b}
#brand {font: bold 15pt "Segoe UI";color:#f3f6ff}
#heading {font-weight:bold;color:#e7edf9}
#muted {color:#94a5c0;font-size:9pt}
#accent {color:#61dfcc;font:bold 10pt Consolas}
#summary {color:#83e5bf; font:11pt Consolas}
QLineEdit,QComboBox,QPushButton {background:#20293a;border:1px solid #32405a;
 border-radius:6px;padding:5px 10px;min-height:20px}
QLineEdit:focus,QPushButton:hover,QComboBox:hover {border-color:#58cbbd}
QPushButton:pressed,QPushButton:checked {background:#19413f;color:#73f1db}
QPushButton:disabled {color:#6e7b91}
#open {background:#67e1ca;color:#102329;font-weight:bold;padding:6px 17px}
#open:hover {background:#91f2df}
QListWidget,QTreeWidget,QTextEdit {border:0;background:#111620;outline:0}
QTreeWidget::item {height:30px}
QTreeWidget::item:selected {background:#263954;color:white}
QTreeWidget::item:hover {background:#202b3e}
QTextEdit {background:#0d121b;selection-background-color:#33567f;font:11pt Consolas}
QSplitter::handle {background:#2a3548}
QScrollBar:vertical {background:#121822;width:10px}
QScrollBar:horizontal {background:#121822;height:10px}
QScrollBar::handle {background:#39465b;border-radius:4px;min-height:25px;min-width:25px}
QScrollBar::add-line,QScrollBar::sub-line {width:0;height:0}
QToolTip {background:#263145;color:white;border:1px solid #475573}
"""


def logo():
    pix = QPixmap(64, 64)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor("#66e9d1"), 5, Qt.SolidLine, Qt.RoundCap))
    p.drawArc(6, 6, 52, 52, 175 * 16, 305 * 16)
    p.drawPolyline([QPoint(22, 23), QPoint(33, 34), QPoint(33, 49)])
    p.drawLine(33, 34, 44, 23)
    p.setBrush(QColor("#66e9d1"))
    for x in (22, 44):
        p.drawEllipse(QPoint(x, 23), 3, 3)
    p.end()
    return QIcon(pix)


class Timeline(QStyledItemDelegate):
    def sizeHint(self, option, index):
        return QSize(260, 80)

    def paint(self, painter, option, index):
        commit = index.data(Qt.UserRole)
        rect = option.rect
        painter.save()
        painter.translate(rect.topLeft())
        painter.setRenderHint(QPainter.Antialiasing)
        active = option.state & QStyle.State_Selected
        if active or option.state & QStyle.State_MouseOver:
            painter.fillRect(
                0, 2, rect.width(), 76, QColor("#203344" if active else "#1a2230")
            )
        painter.setPen(QPen(QColor("#365064"), 2))
        painter.drawLine(16, 0, 16, 80)
        painter.setBrush(QColor("#62e5c9" if active else "#7a96bc"))
        painter.drawEllipse(QPoint(16, 21), 6 if active else 4, 6 if active else 4)
        painter.setPen(QColor("#63e0ca"))
        painter.setFont(QFont("Consolas", 10))
        painter.drawText(32, 25, commit.oid[:8])
        painter.setPen(QColor("#9aacc6"))
        painter.setFont(QFont("Segoe UI", 9))
        painter.drawText(
            rect.width() - 128, 25, commit.when.strftime("%Y-%m-%d  %H:%M")
        )
        for y, text, color, size in [
            (47, commit.title, "#f1f5fc", 10),
            (67, commit.author, "#98a9c3", 9),
        ]:
            font = QFont("Microsoft YaHei UI", size)
            painter.setFont(font)
            painter.setPen(QColor(color))
            painter.drawText(
                32,
                y,
                QFontMetrics(font).elidedText(text, Qt.ElideRight, rect.width() - 42),
            )
        painter.restore()


def render_code(text: str, patch: bool) -> str:
    """Render escaped text with old/new line numbers for unified diffs."""
    rows = []
    old = new = 0
    in_hunk = False
    lines = text.split("\n", 5000)
    if not lines[-1]:
        lines.pop()
    for number, line in enumerate(lines[:5000], 1):
        bg, fg = "#0d121b", "#d0dced"
        left, right = "", str(number)
        if patch:
            right = ""
            if line.startswith("diff --git"):
                in_hunk = False
            hunk = re.match(r"@@ -(\d+)(?:,\d+)? \+(\d+)", line)
            if hunk:
                old, new = map(int, hunk.groups())
                in_hunk = True
                bg, fg = "#19283f", "#8dbbff"
            elif in_hunk and line.startswith(("+", "-", " ")):
                if not line.startswith("+"):
                    left = str(old)
                    old += 1
                if not line.startswith("-"):
                    right = str(new)
                    new += 1
                if line.startswith("+"):
                    bg, fg = "#10302c", "#9ae9c7"
                elif line.startswith("-"):
                    bg, fg = "#391e2b", "#ff9fac"
            else:
                fg = "#8196b4"
        gutter = f"{left:>5} {right:>5}  " if patch else f"{right:>5}  "
        rows.append(
            f'<tr bgcolor="{bg}"><td style="white-space:pre;color:#788da9">{gutter}</td>'
            f'<td style="white-space:pre;color:{fg}">{escape(line.expandtabs(4))}</td></tr>'
        )
    if len(lines) > 5000:
        rows.append('<tr><td colspan="2">仅预览前 5000 行</td></tr>')
    return (
        '<table width="100%" cellspacing="0" cellpadding="2">'
        + "".join(rows)
        + "</table>"
    )
