import json
from collections import Counter, defaultdict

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

# counts[year][metric][level]
counts = defaultdict(lambda: defaultdict(Counter))
for p in data.values():
    for metric in metrics:
        counts[p["year"]][metric][p["assessments"][metric]["manual"]["value"]] += 1
years = sorted(counts)

for metric in metrics:
    mname = metric.replace(" ", "\\\\")  # multiline name
    print(f"\\multirow{{3}}{{*}}{{\\makecell[l]{{{mname}}}}}", end="")
    for i, level in enumerate(("High", "Medium", "Low")):
        print(f"{'& ' if i else ' & '}\\{level.lower()}", end="")
        for year in years:
            c = counts[year][metric]
            pct = round(100 * c[level] / sum(c.values()))
            print(f" & \\cellcolor{{gray!15}}{pct}" if pct > 50 else f" & {pct}", end="")
        print(" \\\\")
    print("\\hline")
