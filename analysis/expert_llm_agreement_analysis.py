"""Appendix C: every case where the final expert assessment differs from the LLM assessment."""
import json
from collections import Counter

with open("results/assessments.json") as f:
    data = json.load(f)

cases = [
    (p["name"], metric, m)
    for p in data.values()
    for metric, m in p["assessments"].items()
    if m["manual"]["value"] != m["arbitrator"]["value"]
]

print(f"Expert-LLM disagreements: {len(cases)}")
for name, metric, m in cases:
    print(f"\n{name} | {metric}")
    print(f"  Expert: {m['manual']['value']}. {m['manual']['why']}")
    print(f"  LLM:    {m['arbitrator']['value']}. {m['arbitrator']['why']}")

print("\nBy metric:")
for metric, k in Counter(metric for _, metric, _ in cases).most_common():
    print(f"  {metric}: {k}")
