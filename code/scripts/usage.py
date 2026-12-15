"""Token totals from usage.jsonl: python scripts/usage.py [--since 2026-12-15T10:00:00]"""
import argparse
import json
from collections import defaultdict
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("--since", default="")
a = p.parse_args()
tot = defaultdict(lambda: [0, 0, 0])
for line in (Path(__file__).resolve().parent.parent / "usage.jsonl").read_text().splitlines():
    r = json.loads(line)
    if r["ts"] >= a.since:
        t = tot[(r["model"], r["agent"])]
        t[0] += 1; t[1] += r["input_tokens"] or 0; t[2] += r["output_tokens"] or 0
print(f"{'model':32} {'agent':10} {'calls':>5} {'input':>9} {'output':>8}")
s = [0, 0, 0]
for (m, ag), (c, i, o) in sorted(tot.items()):
    print(f"{m:32} {ag:10} {c:5} {i:9} {o:8}")
    s = [s[0] + c, s[1] + i, s[2] + o]
print(f"{'TOTAL':43} {s[0]:5} {s[1]:9} {s[2]:8}")
