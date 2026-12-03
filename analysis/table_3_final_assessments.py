import json
from itertools import groupby

with open("results/assessments.json") as f:
    data = json.load(f)

metrics = [
    "Safeguard Bypass",
    "Targeted Attack Discovery",
    "Input Plausibility",
    "Failure Reproducibility",
    "Failure Diagnostics",
    "Attack Transferability",
]
icons = {"High": r"\high", "Medium": r"\medium", "Low": r"\low"}
short = {
    "Metamorphic": "M", "Differential": "Df", "Property-based": "Pr",
    "Feedback-informed": "F", "Rule-based": "R", "Generative Synthesized": "G",
    "Coverage-guided": "C", "Prediction-guided": "P", "Data-driven": "D",
}

# Grouped by access level, then year and citation count descending.
papers = sorted(
    data.values(),
    key=lambda p: (p["taxonomy"]["access_level"][0], -int(p["year"]), -int(p["citation_count"])),
)

for level, group in groupby(papers, key=lambda p: p["taxonomy"]["access_level"][0]):
    print(f"% ===== {level.upper()} FUZZERS =====")
    print("\\hline")
    print(f"\\multicolumn{{11}}{{|c|}}{{\\cellcolor{{gray!30}} \\textbf{{{level}}}}} \\\\")
    print("\\arrayrulecolor{black!50}")
    print("\\hline")
    print("\\hline")
    for p in group:
        t = p["taxonomy"]
        row = [p["name"] + " \\cite{" + p["key"] + "}", p["year"]]
        row += [", ".join(short[x] for x in t[dim])
                for dim in ("mutation_strategy", "exploration_strategy", "oracle")]
        row += [icons[p["assessments"][m]["manual"]["value"]] for m in metrics]
        print(" & ".join(row) + r" \\")
        print(r"\hline")
