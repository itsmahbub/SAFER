"""
Table 8: per-metric agreement among the three experts (all three assign the same
rating independently) and between the LLM preliminary and final expert assessments.
"""
import json
from expert_assessments import load_expert_ratings

with open("results/assessments.json") as f:
    data = json.load(f)
experts = load_expert_ratings()  # {expert: {metric: {paper title: rating}}}

metrics = [
    "Safeguard Bypass",
    "Targeted Attack Discovery",
    "Input Plausibility",
    "Failure Reproducibility",
    "Failure Diagnostics",
    "Attack Transferability",
]
total = len(data)

def share(n, d):
    return f"{n}/{d} ({round(100 * n / d, 1)}\\%)"

all_expert = all_llm = 0
for metric in metrics:
    expert = sum(
        len({ratings[metric][title] for ratings in experts.values()}) == 1
        for title in experts["E1"][metric]
    )
    llm = sum(
        p["assessments"][metric]["manual"]["value"] == p["assessments"][metric]["arbitrator"]["value"]
        for p in data.values()
    )
    print(f"{metric} & {share(expert, total)} & {share(llm, total)} \\\\")
    all_expert += expert
    all_llm += llm

n = total * len(metrics)
print("\\hline")
print(f"\\textbf{{Overall}} & \\textbf{{{share(all_expert, n)}}} & \\textbf{{{share(all_llm, n)}}} \\\\")
