import json
from collections import Counter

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
total = len(data)

# Table 4: share of papers rated High, Medium, or Low on each metric.
for metric in metrics:
    counts = Counter(p["assessments"][metric]["manual"]["value"] for p in data.values())
    row = [metric]
    for level in ("High", "Medium", "Low"):
        pct, count = f"{100 * counts[level] / total:.1f}\\%", f"({counts[level]})"
        if counts[level] > total / 2:  # bold the majority group
            pct, count = rf"\textbf{{{pct}}}", rf"\textbf{{{count}}}"
        row += [pct, count]
    print(" & ".join(row) + r" \\")

# Figure 3: number of fuzzers rated High on zero to six metrics.
high_counts = Counter(
    sum(p["assessments"][m]["manual"]["value"] == "High" for m in metrics)
    for p in data.values()
)
print()
print("% Figure 3: fuzzers by number of metrics rated High")
for k in range(len(metrics) + 1):
    print(f"{k}: {high_counts[k]}")
at_most_two = sum(high_counts[k] for k in range(3))
print(f"At most two: {at_most_two}/{total} ({at_most_two / total * 100:.1f}%)")
