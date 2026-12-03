"""Number of papers in each taxonomy category (the category sizes in the Table 5 header).
A paper can belong to more than one category within a dimension."""
import json
from collections import Counter

with open("results/assessments.json") as f:
    data = json.load(f)

for dim in ("access_level", "mutation_strategy", "exploration_strategy", "oracle"):
    counts = Counter(cat for p in data.values() for cat in p["taxonomy"][dim])
    print(dim)
    for cat, k in counts.most_common():
        print(f"  {cat}: {k}")
