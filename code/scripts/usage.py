"""Token totals from usage.jsonl: python scripts/usage.py [--since 2026-12-15T10:00:00]"""
import argparse
import json
from collections import defaultdict
from pathlib import Path

# $ per 1M tokens (input, output), Anthropic first-party; Haiku 5.5 price for prompts <= 100K tokens
PRICES = {
    "anthropic/claude-haiku-5-5": (0.10, 0.50),
    "anthropic/claude-sonnet-5-5": (2.00, 10.00),
}


def cost(model: str, i: int, o: int) -> float | None:
    p = PRICES.get(model)
    return None if p is None else (i * p[0] + o * p[1]) / 1e6


p = argparse.ArgumentParser()
p.add_argument("--since", default="")
a = p.parse_args()
tot = defaultdict(lambda: [0, 0, 0])
for line in (Path(__file__).resolve().parent.parent / "usage.jsonl").read_text().splitlines():
    r = json.loads(line)
    if r["ts"] >= a.since:
        t = tot[(r["model"], r["agent"])]
        t[0] += 1; t[1] += r["input_tokens"] or 0; t[2] += r["output_tokens"] or 0
print(f"{'model':32} {'agent':10} {'calls':>5} {'input':>9} {'output':>8} {'$':>9}")
s, usd = [0, 0, 0], 0.0
for (m, ag), (c, i, o) in sorted(tot.items()):
    d = cost(m, i, o)
    usd += d or 0
    print(f"{m:32} {ag:10} {c:5} {i:9} {o:8} {('%.5f' % d) if d is not None else '?':>9}")
    s = [s[0] + c, s[1] + i, s[2] + o]
print(f"{'TOTAL':43} {s[0]:5} {s[1]:9} {s[2]:8} {usd:9.5f}")
