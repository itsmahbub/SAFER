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
# Column order: Access, Mutation, Exploration, Oracle.
columns = [
    ("access_level", ["Whitebox", "Greybox", "Blackbox"]),
    ("mutation_strategy", ["Feedback-informed", "Rule-based", "Generative Synthesized"]),
    ("exploration_strategy", ["Coverage-guided", "Prediction-guided", "Data-driven"]),
    ("oracle", ["Metamorphic", "Differential", "Property-based"]),
]

# counts[metric][category][level]; a paper counts once in each category it belongs to.
counts = defaultdict(lambda: defaultdict(Counter))
for p in data.values():
    for metric in metrics:
        level = p["assessments"][metric]["manual"]["value"]
        for dim, _ in columns:
            for cat in p["taxonomy"][dim]:
                counts[metric][cat][level] += 1

def cell(metric, cat, level):
    total = sum(counts[metric][cat].values())
    pct = 0 if total == 0 else round(100 * counts[metric][cat][level] / total)
    return f"\\cellcolor{{gray!15}}{pct}" if pct > 50 else f"{pct}"

for metric in metrics:
    mname = metric.replace(" ", "\\\\")  # multiline name
    for i, level in enumerate(("High", "Medium", "Low")):
        lead = f"\\multirow{{3}}{{*}}{{\\makecell[l]{{{mname}}}}}" if i == 0 else ""
        print(lead + f"& \\{level.lower()}", end=" ")
        for _, cats in columns:
            for cat in cats:
                print(f"& {cell(metric, cat, level)}", end=" ")
        print("\\\\")
    print("\\hline\n")
