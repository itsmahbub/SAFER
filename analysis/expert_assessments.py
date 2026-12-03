"""Reads the independent expert ratings from manual_validation/assessments_author{1,2,3}.xlsx."""
from openpyxl import load_workbook


def load_expert_ratings():
    """Return {expert: {metric: {paper title: rating}}}."""
    experts = {}
    for i in (1, 2, 3):
        wb = load_workbook(f"manual_validation/assessments_author{i}.xlsx", read_only=True)
        experts[f"E{i}"] = {
            ws.title: {row[0]: row[4] for row in ws.iter_rows(min_row=2, values_only=True) if row[0]}
            for ws in wb.worksheets
        }
    return experts
