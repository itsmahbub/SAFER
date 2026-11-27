"""
Per-paper, per-metric verdicts of the three experts next to the consolidated
verdict and the arbitrator verdict.

Expert verdicts come from the "manual" field in each assessments_authorN.json
file; the consolidated verdict is the "manual" field in assessments.json and
the arbitrator verdict is the "arbitrator" field in assessments.json.

Each row is one paper; each metric contributes five cells: E1, E2, E3, Final,
Arbitrator. An expert or arbitrator cell is grayed when it differs from the
consolidated verdict.
"""
import json
from require_current_metrics import require_current_metrics

CONSOLIDATED_FILE = "results/assessments.json"
AUTHOR_FILES = {
    "E1": "results/assessments_author1.json",
    "E2": "results/assessments_author2.json",
    "E3": "results/assessments_author3.json",
}

assessment_fields = [
    "Safeguard Bypass",
    "Targeted Attack Discovery",
    "Input Plausibility",
    "Failure Reproducibility",
    "Failure Diagnostics",
    "Attack Transferability"
]

# Value to LaTeX icon mapping
latex_icon_map = {
    "High": r"\high",
    "Medium": r"\medium",
    "Low": r"\low",
    "N/A": r"\textit{N/A}",
}

with open(CONSOLIDATED_FILE, "r") as f:
    data = json.load(f)
require_current_metrics(data)

authors = {}
for label, path in AUTHOR_FILES.items():
    with open(path, "r") as f:
        authors[label] = json.load(f)
    require_current_metrics(authors[label])
    assert set(authors[label].keys()) == set(data.keys()), \
        f"Paper keys in {path} differ from {CONSOLIDATED_FILE}!"

def format_value(val):
    return latex_icon_map.get(val, val)

def gray_cell(val):
    return r"\cellcolor{gray!20}" + val

def to_latex_row(paper_key, paper):
    paper_info = paper["name"] + " \\cite{" + paper["key"] + "}"
    row = [paper_info]
    for field in assessment_fields:
        final = paper["assessments"][field]["manual"]["value"]
        for label in AUTHOR_FILES:
            verdict = authors[label][paper_key]["assessments"][field]["manual"]["value"]
            cell = format_value(verdict)
            row.append(gray_cell(cell) if verdict != final else cell)
        row.append(format_value(final))
        arbitrator = paper["assessments"][field]["arbitrator"]["value"]
        cell = format_value(arbitrator)
        row.append(gray_cell(cell) if arbitrator != final else cell)
    return " & ".join(row) + r" \\"

# Table header: one group of (E1, E2, E3, Final, Arbitrator) columns per metric
field_abbreviations = {
    "Safeguard Bypass": "SB",
    "Targeted Attack Discovery": "TA",
    "Input Plausibility": "IP",
    "Failure Reproducibility": "FR",
    "Failure Diagnostics": "FD",
    "Attack Transferability": "AT",
}
sub_columns = list(AUTHOR_FILES) + ["F", "A"]
group_spec = "c|" * len(sub_columns)
n_columns = 1 + len(assessment_fields) * len(sub_columns)

print(r"\begin{table*}[h]")
print(r"\begin{threeparttable}")
print(r"\centering")
print(r"\footnotesize")
print(r"\setlength{\tabcolsep}{3.5pt}")
print(r"% \renewcommand{\arraystretch}{1.1}")
print(r"\caption{Individual expert assessments and consolidated final "
      r"assessments for each paper across all six metrics. Gray cells "
      r"indicate a disagreement with the final assessment. "
      r"(\textbf{E1}--\textbf{E3}=Experts, \textbf{F}=Final, "
      r"\textbf{A}=Arbitrator)}")
print(r"\label{tab:experts_vs_final_assessment}")
print(r"\begin{tabular}{|l|")
for _ in assessment_fields:
    print("  " + group_spec)
print(r"}")
print(r"\hline")
print()
print(r"\hline")
print()
print(r"\multicolumn{1}{|c|}{\multirow{2}{*}{\textbf{Paper}}}")
for field in assessment_fields:
    print(rf"& \multicolumn{{{len(sub_columns)}}}{{c|}}"
          rf"{{\textbf{{{field_abbreviations[field]}}}}}")
print(r"\\")
print(rf"\cline{{2-{n_columns}}}")
for _ in assessment_fields:
    print("& " + " & ".join(sub_columns))
print(r"\\")
print(r"\hline")

# Print LaTeX rows (sorted by access level, year, then citation count)
records = []
for paper_title, paper in data.items():
    access_level = paper.get("taxonomy", {}).get("access_level")[0]
    year = int(paper.get("year", 0))
    citation_count = int(paper.get("citation_count", 0))
    row = to_latex_row(paper_title, paper)
    records.append((access_level, -year, -citation_count, row))

records.sort()
for _, _, _, row in records:
    print(row)
    print("\\hline")

print(r"\end{tabular}")
print(r"\end{threeparttable}")
print(r"\end{table*}")
