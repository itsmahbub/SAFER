"""
Builds a spreadsheet for expert review of the LLM-assisted preliminary assessments.

One tab per metric and one row per paper, with the columns:
    Paper Title | LLM Evidence | LLM Rationale | LLM Assessment | Manual Assessment | Note

The LLM columns come from the "arbitrator" record in the input file. Manual
Assessment (with a dropdown of allowed values) and Note are left empty for the
expert to fill in.

Usage (from the repository root):
    python analysis/build_manual_validation_sheet.py [input.json] [output.xlsx]

Defaults: results/assessments.json -> manual_validation/assessments_template.xlsx
"""
import csv
import json
import os
import sys

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation

src = sys.argv[1] if len(sys.argv) > 1 else "results/assessments.json"
out = sys.argv[2] if len(sys.argv) > 2 else "manual_validation/assessments_template.xlsx"

METRICS = [
    "Safeguard Bypass",
    "Targeted Attack Discovery",
    "Input Plausibility",
    "Failure Reproducibility",
    "Failure Diagnostics",
    "Attack Transferability",
]
HEADERS = ["Paper Title", "LLM Evidence", "LLM Rationale",
           "LLM Assessment", "Manual Assessment", "Note"]
WIDTHS = [40, 70, 70, 14, 14, 50]
ACCESS_ORDER = {"Blackbox": 0, "Greybox": 1, "Whitebox": 2}

with open(src, encoding="utf-8") as f:
    data = json.load(f)

# Full titles come from the literature-selection records, matched on tool name.
titles = {}
for path in ("selection/screened.csv", "selection/snowballed.csv"):
    with open(path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            if row["Decision"] == "Included":
                titles[row["Tool Name"]] = row["Title"]
missing = [p["name"] for p in data.values() if p["name"] not in titles]
if missing:
    raise ValueError(f"No title found for: {missing}")

# Grouped by access level, then year and citations descending (as in Table 3).
papers = sorted(
    data.values(),
    key=lambda p: (ACCESS_ORDER.get(p["taxonomy"]["access_level"][0], 9),
                   -int(p["year"]), -int(p["citation_count"])),
)

FONT = "Arial"
thin = Side(style="thin", color="BFBFBF")
border = Border(left=thin, right=thin, top=thin, bottom=thin)
head_fill = PatternFill("solid", start_color="1F3864")
wrap_top = Alignment(wrap_text=True, vertical="top")
center_top = Alignment(horizontal="center", vertical="top")

wb = Workbook()
wb.remove(wb.active)

for metric in METRICS:
    ws = wb.create_sheet(metric)
    for col, (h, w) in enumerate(zip(HEADERS, WIDTHS), start=1):
        c = ws.cell(row=1, column=col, value=h)
        c.font = Font(name=FONT, bold=True, color="FFFFFF")
        c.fill = head_fill
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = border
        ws.column_dimensions[c.column_letter].width = w

    for r, p in enumerate(papers, start=2):
        llm = p["assessments"][metric]["arbitrator"]
        # Manual Assessment and Note are left empty for the expert.
        values = [titles[p["name"]], llm.get("evidence", ""), llm.get("why", ""),
                  llm.get("value", ""), None, None]
        for col, v in enumerate(values, start=1):
            c = ws.cell(row=r, column=col, value=v)
            c.font = Font(name=FONT, size=10, bold=(col == 1))
            c.alignment = center_top if col in (4, 5) else wrap_top
            c.border = border

    last = len(papers) + 1
    allowed = "High,Medium,Low" + (",N/A" if metric == "Input Plausibility" else "")
    dv = DataValidation(type="list", formula1=f'"{allowed}"', allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"E2:E{last}")
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:F{last}"

os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
wb.save(out)
print(f"saved {out}: {len(papers)} papers x {len(METRICS)} metrics")
