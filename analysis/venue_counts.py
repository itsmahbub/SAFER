"""Table 10: number of selected papers per venue, with venue rank."""
import json
from collections import Counter

with open("results/assessments.json") as f:
    data = json.load(f)
with open("venues.json") as f:
    venues = json.load(f)

counts = Counter(p["conf/journal"] for p in data.values()).most_common()

for heading, kind in (("Conferences", "conference"), ("Journals", "journal")):
    if kind == "journal":
        print("\\midrule")
    print(f"\\multicolumn{{3}}{{l}}{{\\textbf{{{heading}}}}} \\\\ \\midrule")
    for venue, k in counts:
        if venues[venue]["type"] == kind:
            print(f"{venue} & {venues[venue]['rank']} & {k} \\\\")
