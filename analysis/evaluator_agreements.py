"""
Section 3.2: evaluator agreement and, where the two evaluators disagree, which
evaluator the arbitrator sided with and how often each matches the final expert
assessment.
"""
import json

with open("results/assessments.json") as f:
    data = json.load(f)

records = [m for p in data.values() for m in p["assessments"].values()]
disagree = [m for m in records if m["chatgpt"]["value"] != m["gemini"]["value"]]
n = len(disagree)

def count(a, b):
    return sum(m[a]["value"] == m[b]["value"] for m in disagree)

def share(k):
    return f"{k}/{n} ({100 * k / n:.1f}%)"

third = sum(m["arbitrator"]["value"] not in (m["chatgpt"]["value"], m["gemini"]["value"]) for m in disagree)

print(f"Evaluators agree           : {len(records) - n}/{len(records)}")
print(f"Evaluators disagree        : {n}/{len(records)}")
print(f"Arbitrator = ChatGPT       : {share(count('arbitrator', 'chatgpt'))}")
print(f"Arbitrator = Gemini        : {share(count('arbitrator', 'gemini'))}")
print(f"Arbitrator = third value   : {third}")
print(f"Final expert = Arbitrator  : {share(count('manual', 'arbitrator'))}")
print(f"Final expert = Gemini      : {share(count('manual', 'gemini'))}")
print(f"Final expert = ChatGPT     : {share(count('manual', 'chatgpt'))}")
