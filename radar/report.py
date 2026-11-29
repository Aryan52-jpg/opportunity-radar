"""Write the daily Excel report and a Markdown summary."""
from __future__ import annotations

from pathlib import Path
from urllib.parse import quote_plus

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

from .models import Opportunity

COLUMNS = [
    ("Score", 7), ("Title", 45), ("Org", 20), ("Location", 25), ("Why it fits", 60),
    ("Deadline", 12), ("Posted", 12), ("Source", 11), ("Link", 14), ("Alumni search", 16),
]


def alumni_search_url(org: str, college: str) -> str:
    """A LinkedIn people-search link you open yourself, to find alumni at the org."""
    q = f'"{org}" "{college}"' if college and college != "Your College" else f'"{org}"'
    return "https://www.linkedin.com/search/results/people/?keywords=" + quote_plus(q)


def write_excel(ops: list[Opportunity], path: Path, college: str = "") -> Path:
    wb = Workbook()
    ws = wb.active
    ws.title = "Opportunities"
    header_fill = PatternFill("solid", fgColor="1F3A5F")
    for c, (name, width) in enumerate(COLUMNS, start=1):
        cell = ws.cell(row=1, column=c, value=name)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        ws.column_dimensions[get_column_letter(c)].width = width
    ws.freeze_panes = "A2"

    link_font = Font(color="0563C1", underline="single")
    fills = {9: "C6EFCE", 7: "E2F0D9", 0: "FFF2CC"}
    for r, o in enumerate(ops, start=2):
        values = [o.score, o.title, o.org, o.location, o.why, o.deadline, o.posted, o.source]
        for c, v in enumerate(values, start=1):
            ws.cell(row=r, column=c, value=v).alignment = Alignment(wrap_text=c in (2, 5), vertical="top")
        link = ws.cell(row=r, column=9, value="Open")
        link.hyperlink, link.font = o.url, link_font
        if o.source != "web":
            alum = ws.cell(row=r, column=10, value="Find alumni")
            alum.hyperlink, alum.font = alumni_search_url(o.org, college), link_font
        tier = next(k for k in sorted(fills, reverse=True) if (o.score or 0) >= k)
        ws.cell(row=r, column=1).fill = PatternFill("solid", fgColor=fills[tier])
    ws.auto_filter.ref = ws.dimensions

    path.parent.mkdir(parents=True, exist_ok=True)
    wb.save(path)
    return path


def markdown_summary(ops: list[Opportunity], top: int = 25) -> str:
    if not ops:
        return "No new opportunities above your score threshold today."
    lines = [f"**{len(ops)} new opportunities** (top {min(top, len(ops))} below)\n",
             "| Score | Opportunity | Location | Why |", "|---|---|---|---|"]
    for o in ops[:top]:
        title = o.title.replace("|", "/")
        lines.append(f"| {o.score} | [{title}]({o.url}) — {o.org} | {o.location.replace('|', '/')} | {o.why.replace('|', '/')} |")
    return "\n".join(lines)
