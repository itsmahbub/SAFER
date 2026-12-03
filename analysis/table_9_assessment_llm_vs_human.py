import json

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

# Grouped by access level, then year and citation count descending.
papers = sorted(
    data.values(),
    key=lambda p: (p["taxonomy"]["access_level"][0], -int(p["year"]), -int(p["citation_count"])),
)

for p in papers:
    row = [p["name"] + " \\cite{" + p["key"] + "}"]
    for metric in metrics:
        llm = icons[p["assessments"][metric]["arbitrator"]["value"]]
        expert = icons[p["assessments"][metric]["manual"]["value"]]
        if llm != expert:  # gray cells mark a disagreement
            llm, expert = r"\cellcolor{gray!20}" + llm, r"\cellcolor{gray!20}" + expert
        row += [llm, expert]
    print(" & ".join(row) + r" \\")
    print("\\hline")
