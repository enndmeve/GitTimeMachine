"""Standalone HTML with inline vector graphics and escaped repository text."""

from html import escape

from .analysis import Activity
from .charts import dashboard

NOTE = "按本机日期和作者名汇总。合并按第一父提交计算，可能重复计入分支改动。二进制文件只计变更次数。"


def report_html(data: Activity) -> str:
    title = escape(data.project) + " · 开发活动报告"

    def table(caption, headers, rows):
        head = "".join(f"<th>{escape(h)}</th>" for h in headers)
        body = "".join(
            "<tr>" + "".join(f"<td>{escape(str(cell))}</td>" for cell in row) + "</tr>"
            for row in rows
        )
        return f"<h2>{caption}</h2><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table>"

    daily = table(
        "每日活动",
        ["日期", "提交", "新增行", "删除行"],
        ((day, v.count, v.added, v.removed) for day, v in sorted(data.daily.items())),
    )
    authors = table("贡献者", ["作者", "提交次数"], data.authors.most_common())
    files = table("变更文件", ["仓库相对路径", "提交次数"], data.files.most_common())
    log = table(
        "提交清单",
        ["提交号", "本地时间", "作者", "标题"],
        (
            (c.oid[:12], c.when.strftime("%Y-%m-%d %H:%M"), c.author, c.title)
            for c in data.commits
        ),
    )
    return f"""<!doctype html>
<html lang="zh-CN"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
body{{background:#111620;color:#e8effc;margin:36px auto;padding:0 4%;max-width:1100px;font:15px/1.65 system-ui,sans-serif;overflow-wrap:anywhere}}
svg{{width:100%;height:auto}}small,h2{{color:#62e3c1}}p{{color:#a8bad4}}
table{{border-collapse:collapse;width:100%;background:#192232}}
th,td{{padding:9px 14px;border-bottom:1px solid #303e54;text-align:left}}
th{{background:#26354a}}h2{{margin-top:36px;font-size:19px}}
@media print{{body,table,th,p,h2{{background:white;color:black}}tr{{break-inside:avoid}}}}
</style>
<body><small>GitTimeMachine</small><h1>{title}</h1>
<p>{escape(data.filters)}</p>{dashboard(data)}<p>{NOTE}</p>
{daily}{authors}{files}{log}</body></html>"""
