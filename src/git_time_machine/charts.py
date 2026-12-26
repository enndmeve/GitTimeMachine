"""Self-contained SVG shared between Qt and the offline report."""

from datetime import timedelta
from html import escape
from math import ceil

from .analysis import Activity, Day

GREEN = "#62e3c1"
RED = "#ff8aa0"
BLUE = "#8fb6ff"
MUTED = "#9daec7"
WHITE = "#edf4ff"


def dashboard(data: Activity) -> str:
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1100" height="694" viewBox="0 0 1100 694">'
    ]

    def box(x, y, w, h, color="#192232", r=12):
        parts.append(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{color}"/>'
        )

    def text(x, y, value, size=14, color=WHITE, anchor="start"):
        value = escape(str(value))
        parts.append(
            f'<text x="{x}" y="{y}" font-family="Microsoft YaHei UI, sans-serif" font-size="{size}" fill="{color}" text-anchor="{anchor}">{value}</text>'
        )

    box(0, 0, 1100, 694, "#111620", 0)
    if not data.daily:
        text(550, 330, "当前筛选范围内没有提交", 20, MUTED, "middle")
        return "".join(parts) + "</svg>"
    start, end = min(data.daily), max(data.daily)
    totals = [
        ("提交次数", len(data.commits), WHITE),
        ("活跃天数", len(data.daily), BLUE),
        ("贡献者", len(data.authors), WHITE),
        ("新增行", sum(d.added for d in data.daily.values()), GREEN),
        ("删除行", sum(d.removed for d in data.daily.values()), RED),
    ]
    for i, (label, n, color) in enumerate(totals):
        x = i * 222
        box(x, 0, 212, 82)
        text(x + 19, 26, label, 14, MUTED)
        text(x + 18, 64, f"{n:,}", 29, color)

    box(0, 94, 1100, 207)
    monday = end - timedelta(days=end.weekday() + 52 * 7)
    text(20, 124, "提交热力图", 18)
    text(145, 124, f"{monday}  —  {end}   ·   53 周", 13, MUTED)
    colors = ["#2a374b", "#225956", "#247e74", "#39b299", GREEN]
    text(855, 124, "每日提交", 12, MUTED)
    for j, label in enumerate(("0", "1", "2", "3", "4+")):
        box(918 + j * 33, 113, 11, 11, colors[j], 2)
        text(932 + j * 33, 123, label, 11, MUTED)
    for i, label in enumerate("一二三四五六日"):
        text(24, 169 + i * 19, label, 12, MUTED)
    for w in range(53):
        week = monday + timedelta(days=7 * w)
        if week.day <= 7:
            text(69 + w * 19, 150, f"{week.month}月", 11, MUTED)
        for weekday in range(7):
            day = week + timedelta(days=weekday)
            if day <= end:
                count = data.daily.get(day, Day()).count
                box(69 + w * 19, 157 + weekday * 19, 15, 15, colors[min(count, 4)], 3)

    box(0, 313, 1100, 174)
    span = (end - start).days + 1
    step = max(1, ceil(span / 28))
    bins = [Day() for _ in range(ceil(span / step))]
    for day, values in data.daily.items():
        bucket = bins[(day - start).days // step]
        bucket.added += values.added
        bucket.removed += values.removed
    text(20, 343, "增删趋势", 18)
    text(133, 343, f"{start}  —  {end}   ·   每 {step} 天汇总", 13, MUTED)
    text(920, 343, "● 新增", 13, GREEN)
    text(1000, 343, "● 删除", 13, RED)
    peak = max(1, max(max(b.added, b.removed) for b in bins))
    box(58, 452, 1020, 1, "#43516a", 0)
    text(48, 374, peak, 12, MUTED, "end")
    text(48, 455, "0", 12, MUTED, "end")
    width = 1020 / len(bins)
    bw = min(34, width * 0.32)
    for i, b in enumerate(bins):
        x = 58 + (i + 0.5) * width
        for offset, n, color in [(-bw - 1, b.added, GREEN), (1, b.removed, RED)]:
            if n:
                height = max(2, 82 * n / peak)
                box(x + offset, 452 - height, bw, height, color, 2)
                if width > 120:
                    text(x + offset + bw / 2, 447 - height, n, 12, color, "middle")
        if i % ceil(len(bins) / 12) == 0:
            text(
                x,
                474,
                (start + timedelta(days=i * step)).strftime("%m/%d"),
                12,
                MUTED,
                "middle",
            )

    for x, title, counts, color in [
        (0, "贡献者", data.authors, BLUE),
        (556, "高频变更文件", data.files, GREEN),
    ]:
        box(x, 499, 544, 195)
        text(x + 20, 530, title, 18)
        text(x + 522, 530, "前 5 名 · 提交次数", 12, MUTED, "end")
        for i, (name, n) in enumerate(counts.most_common(5)):
            y = 559 + i * 28
            short = name if len(name) <= 23 else "…" + name[-22:]
            text(x + 20, y, short, 12)
            box(x + 297, y - 9, 176, 7, "#2b384e", 3)
            box(x + 297, y - 9, 176 * n / max(counts.values()), 7, color, 3)
            text(x + 522, y, n, 13, color, "end")
    return "".join(parts) + "</svg>"
